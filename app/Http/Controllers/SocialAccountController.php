<?php

namespace App\Http\Controllers;

use App\Models\SocialAccount;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Auth;
use Illuminate\Support\Facades\Http;
use Illuminate\Support\Facades\Log;

class SocialAccountController extends Controller
{
    public function index()
    {
        return SocialAccount::where('user_id', Auth::id())
            ->get(['platform', 'platform_username', 'expires_at'])
            ->map(function ($account) {
                return [
                    'platform' => $account->platform,
                    'platform_username' => $account->platform_username,
                    'expires_at' => $account->expires_at,
                    'is_expired' => $account->isExpired(),
                ];
            });
    }

    public function destroy($platform)
    {
        SocialAccount::where('user_id', Auth::id())
            ->where('platform', $platform)
            ->delete();

        return response()->json(null, 204);
    }

    /**
     * Inicia o fluxo OAuth para a plataforma escolhida.
     * Redireciona o utilizador para o provedor (Facebook/Instagram/TikTok).
     */
    public function connect(Request $request, $platform)
    {
        $providers = ['facebook', 'instagram', 'tiktok', 'threads'];

        if (!in_array($platform, $providers, true)) {
            return response()->json([
                'message' => "Integração com '$platform' ainda não está disponível. Plataformas suportadas: Facebook, Instagram, TikTok e Threads.",
            ], 422);
        }

        // Sem credenciais OAuth configuradas não há ligação possível — devolve uma
        // mensagem clara em vez de redirecionar para um URL inválido.
        if (empty(config("services.$platform.client_id"))) {
            return response()->json([
                'message' => "A ligação ao $platform precisa de ser configurada pelo administrador "
                    . "(credenciais de programador no .env). Fala com a equipa técnica para activar.",
                'needs_configuration' => true,
            ], 422);
        }

        // 'state' aleatório guardado na sessão (anti-CSRF de OAuth): impede que um
        // atacante injete o SEU 'code' no callback da vítima e ligue a conta errada.
        $state = bin2hex(random_bytes(16));
        $request->session()->put("oauth_state.$platform", $state);

        $redirectUrl = match ($platform) {
            'facebook', 'instagram' => $this->metaDialogUrl($platform, $state),
            'tiktok' => 'https://www.tiktok.com/v2/auth/authorize/?' . http_build_query([
                'client_key' => config('services.tiktok.client_id'),
                'redirect_uri' => route('social.callback', $platform),
                'state' => $state,
                'scope' => config('services.tiktok.scopes'),
                'response_type' => 'code',
            ]),
            'threads' => 'https://threads.net/oauth/authorize?' . http_build_query([
                'client_id' => config('services.threads.client_id'),
                'redirect_uri' => route('social.callback', $platform),
                'state' => $state,
                'scope' => config('services.threads.scopes'),
                'response_type' => 'code',
            ]),
        };

        return response()->json(['redirect_url' => $redirectUrl]);
    }

    /**
     * Constrói a URL do diálogo OAuth da Meta (Facebook/Instagram).
     * Se houver uma Configuration definida (config_id), usa "Facebook Login for
     * Business" — passa config_id, e são as permissões dessa configuração que
     * valem. Sem config_id, mantém o fluxo clássico baseado em scope.
     */
    private function metaDialogUrl(string $platform, string $state): string
    {
        $params = [
            'client_id' => config("services.$platform.client_id"),
            'redirect_uri' => route('social.callback', $platform),
            'state' => $state,
            'response_type' => 'code',
        ];

        if ($configId = config("services.$platform.config_id")) {
            $params['config_id'] = $configId;
        } else {
            $params['scope'] = config("services.$platform.scopes");
        }

        return 'https://www.facebook.com/' . config('services.facebook.graph_version') . '/dialog/oauth?' . http_build_query($params);
    }

    /**
     * Callback do OAuth: troca o 'code' por um access_token real, obtém os dados
     * da conta e guarda-a. O utilizador é redirecionado de volta para a app.
     */
    public function callback(Request $request, $platform)
    {
        // O utilizador cancelou ou o provedor devolveu erro.
        if ($request->filled('error') || !$request->filled('code')) {
            return $this->backToApp($platform, false, $request->input('error_description', 'Autorização cancelada.'));
        }

        // Valida o 'state' contra o que guardámos na sessão (anti-CSRF de OAuth).
        // pull() consome-o (uso único); sem correspondência exata → recusa.
        $expectedState = $request->session()->pull("oauth_state.$platform");
        if (! $expectedState || ! hash_equals($expectedState, (string) $request->input('state'))) {
            return $this->backToApp($platform, false, 'Sessão de autorização inválida ou expirada. Tenta ligar de novo.');
        }

        try {
            $data = match ($platform) {
                'facebook', 'instagram' => $this->exchangeMeta($platform, $request->input('code')),
                'tiktok' => $this->exchangeTikTok($request->input('code')),
                'threads' => $this->exchangeThreads($request->input('code')),
                default => null,
            };

            if (!$data || empty($data['access_token'])) {
                return $this->backToApp($platform, false, 'Não foi possível obter o token de acesso.');
            }

            SocialAccount::updateOrCreate(
                ['user_id' => Auth::id(), 'platform' => $platform],
                [
                    'access_token' => $data['access_token'],
                    'refresh_token' => $data['refresh_token'] ?? null,
                    'platform_user_id' => $data['platform_user_id'] ?? null,
                    'platform_username' => $data['platform_username'] ?? null,
                    'expires_at' => isset($data['expires_in']) ? now()->addSeconds((int) $data['expires_in']) : null,
                    'metadata' => $data['metadata'] ?? null,
                ]
            );

            return $this->backToApp($platform, true);
        } catch (\Throwable $e) {
            Log::error("OAuth callback falhou ($platform): " . $e->getMessage());
            return $this->backToApp($platform, false, 'Erro ao ligar a conta. Tenta novamente.');
        }
    }

    /**
     * Troca o código por um token de longa duração na Graph API da Meta
     * (Facebook/Instagram) e obtém o id/nome do utilizador.
     */
    private function exchangeMeta(string $platform, string $code): array
    {
        $redirect = route('social.callback', $platform);
        $clientId = config("services.$platform.client_id");
        $secret = config("services.$platform.client_secret");

        // 1) code -> short-lived token
        $short = Http::get('https://graph.facebook.com/' . config('services.facebook.graph_version') . '/oauth/access_token', [
            'client_id' => $clientId,
            'client_secret' => $secret,
            'redirect_uri' => $redirect,
            'code' => $code,
        ])->throw()->json();

        $token = $short['access_token'] ?? null;
        if (!$token) {
            return [];
        }

        // 2) short-lived -> long-lived (~60 dias)
        $long = Http::get('https://graph.facebook.com/' . config('services.facebook.graph_version') . '/oauth/access_token', [
            'grant_type' => 'fb_exchange_token',
            'client_id' => $clientId,
            'client_secret' => $secret,
            'fb_exchange_token' => $token,
        ])->json();

        $token = $long['access_token'] ?? $token;
        $expiresIn = $long['expires_in'] ?? 5184000; // ~60 dias

        // 3) dados do utilizador
        $me = Http::get('https://graph.facebook.com/' . config('services.facebook.graph_version') . '/me', [
            'fields' => 'id,name',
            'access_token' => $token,
        ])->json();

        return [
            'access_token' => $token,
            'expires_in' => $expiresIn,
            'platform_user_id' => $me['id'] ?? null,
            'platform_username' => $me['name'] ?? null,
        ];
    }

    /**
     * Troca o código por tokens na API do TikTok e obtém o nome de utilizador.
     */
    private function exchangeTikTok(string $code): array
    {
        $token = Http::asForm()->post('https://open.tiktokapis.com/v2/oauth/token/', [
            'client_key' => config('services.tiktok.client_id'),
            'client_secret' => config('services.tiktok.client_secret'),
            'code' => $code,
            'grant_type' => 'authorization_code',
            'redirect_uri' => route('social.callback', 'tiktok'),
        ])->throw()->json();

        $access = $token['access_token'] ?? null;
        if (!$access) {
            return [];
        }

        $info = Http::withToken($access)
            ->get('https://open.tiktokapis.com/v2/user/info/', ['fields' => 'open_id,display_name'])
            ->json();

        return [
            'access_token' => $access,
            'refresh_token' => $token['refresh_token'] ?? null,
            'expires_in' => $token['expires_in'] ?? null,
            'platform_user_id' => $token['open_id'] ?? ($info['data']['user']['open_id'] ?? null),
            'platform_username' => $info['data']['user']['display_name'] ?? null,
        ];
    }

    /**
     * Troca o código por um token de longa duração na Threads API (Meta) e
     * obtém o id/username da conta Threads.
     */
    private function exchangeThreads(string $code): array
    {
        // O Threads pode devolver o código com um sufixo "#_" — remove-o.
        if (str_ends_with($code, '#_')) {
            $code = substr($code, 0, -2);
        }

        // 1) code -> token de curta duração (+ user_id da conta Threads)
        $short = Http::asForm()->post('https://graph.threads.net/oauth/access_token', [
            'client_id' => config('services.threads.client_id'),
            'client_secret' => config('services.threads.client_secret'),
            'grant_type' => 'authorization_code',
            'redirect_uri' => route('social.callback', 'threads'),
            'code' => $code,
        ])->throw()->json();

        $token = $short['access_token'] ?? null;
        $userId = $short['user_id'] ?? null;
        if (!$token) {
            return [];
        }

        // 2) curta -> longa duração (~60 dias)
        $long = Http::get('https://graph.threads.net/access_token', [
            'grant_type' => 'th_exchange_token',
            'client_secret' => config('services.threads.client_secret'),
            'access_token' => $token,
        ])->json();

        $token = $long['access_token'] ?? $token;
        $expiresIn = $long['expires_in'] ?? null;

        // 3) dados da conta (id + username)
        $me = Http::withToken($token)->get('https://graph.threads.net/v1.0/me', [
            'fields' => 'id,username',
        ])->json();

        return [
            'access_token' => $token,
            'expires_in' => $expiresIn,
            'platform_user_id' => $me['id'] ?? $userId,
            'platform_username' => $me['username'] ?? null,
        ];
    }

    /**
     * Redireciona o browser de volta para o SPA com o resultado da ligação.
     */
    private function backToApp(string $platform, bool $ok, ?string $message = null)
    {
        $params = $ok
            ? ['social_connected' => $platform]
            : ['social_error' => $platform, 'social_message' => $message];

        return redirect('/?' . http_build_query($params));
    }
}
