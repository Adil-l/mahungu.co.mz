<?php

namespace App\Console\Commands;

use App\Models\SocialAccount;
use Illuminate\Console\Command;
use Illuminate\Support\Facades\Http;

class DiagnosticarFacebook extends Command
{
    protected $signature = 'mahungu:fb-diag {--user= : ID do utilizador cuja conta Facebook ligada será testada}
                                            {--connected : Diagnostica a conta OAuth de Facebook ligada mais recente (qualquer utilizador)}
                                            {--token= : Testar diretamente este access_token (ignora a conta ligada)}
                                            {--page= : Diagnosticar esta Página por ID diretamente (útil quando me/accounts vem vazio, ex.: token de Utilizador de Sistema)}
                                            {--post-test : Publica um post de teste na Página e mostra a resposta crua do Facebook}';

    protected $description = 'Diagnostica o porquê de o Facebook não publicar: mostra permissões concedidas e Páginas visíveis para o token.';

    public function handle(): int
    {
        $token = $this->option('token');

        // Por omissão, diagnostica o token que REALMENTE publica (FACEBOOK_PAGE_TOKEN),
        // a menos que se peça uma conta OAuth via --user ou --connected.
        if (!$token && !$this->option('user') && !$this->option('connected')) {
            $token = config('services.facebook.page_token');
            if ($token) {
                $this->line('A usar FACEBOOK_PAGE_TOKEN (token fixo de publicação — o mesmo que o agendador usa).');
            }
        }

        if (!$token) {
            $query = SocialAccount::where('platform', 'facebook');
            if ($userId = $this->option('user')) {
                $query->where('user_id', $userId);
            }
            $account = $query->latest('id')->first();

            if (!$account) {
                $this->error('Sem FACEBOOK_PAGE_TOKEN no .env e sem conta de Facebook ligada. Usa --token=... ou --user=N.');
                return self::FAILURE;
            }

            $token = $account->access_token;
            $this->line("A usar a conta OAuth #{$account->id} (utilizador {$account->user_id}, '{$account->platform_username}').");
        }

        // 1) Quem é o token (valida que o token funciona de todo)
        $me = Http::get('https://graph.facebook.com/' . config('services.facebook.graph_version') . '/me', [
            'fields' => 'id,name',
            'access_token' => $token,
        ])->json();

        if (isset($me['error'])) {
            $this->error('Token inválido/expirado: ' . ($me['error']['message'] ?? 'erro desconhecido.'));
            return self::FAILURE;
        }
        $this->info("Token OK — utilizador Facebook: {$me['name']} (id {$me['id']}).");

        // 1b) debug_token: diz QUANDO o token foi emitido (issued_at) — serve para
        // saber se a reconexão gerou um token FRESCO ou se ficou o antigo — e a que
        // app pertence. Precisa de um app access token (app_id|app_secret).
        $appId = config('services.facebook.client_id');
        $appSecret = config('services.facebook.client_secret');
        if ($appId && $appSecret) {
            $dbg = Http::get('https://graph.facebook.com/' . config('services.facebook.graph_version') . '/debug_token', [
                'input_token' => $token,
                'access_token' => $appId . '|' . $appSecret,
            ])->json('data', []);
            if ($dbg) {
                $issued = !empty($dbg['issued_at']) ? date('Y-m-d H:i:s', $dbg['issued_at']) . ' UTC' : 'n/d';
                $app = $dbg['application'] ?? '?';
                $appOk = ((string) ($dbg['app_id'] ?? '')) === (string) $appId ? 'OK (esta app)' : "OUTRA APP! ({$dbg['app_id']})";
                $this->line("Token emitido em: {$issued} | app: {$app} [{$appOk}] | tipo: " . ($dbg['type'] ?? '?'));
            }
        }

        // 2) Que permissões foram realmente concedidas vs. recusadas
        $perms = Http::get('https://graph.facebook.com/' . config('services.facebook.graph_version') . '/me/permissions', [
            'access_token' => $token,
        ])->json('data', []);

        $granted = [];
        $declined = [];
        foreach ($perms as $p) {
            if ($p['status'] === 'granted') {
                $granted[] = $p['permission'];
            } else {
                $declined[] = $p['permission'];
            }
        }

        $this->newLine();
        $this->line('Permissões CONCEDIDAS: ' . (implode(', ', $granted) ?: '(nenhuma)'));
        if ($declined) {
            $this->warn('Permissões RECUSADAS:  ' . implode(', ', $declined));
        }

        $precisas = ['pages_show_list', 'pages_manage_posts', 'pages_read_engagement'];
        $faltam = array_diff($precisas, $granted);
        if ($faltam) {
            $this->warn('FALTAM para publicar: ' . implode(', ', $faltam) . ' → volta a ligar a conta e aceita estas permissões.');
        }

        // 3) Páginas que o token consegue gerir (é isto que dá o erro "Nenhuma Página")
        $pages = Http::get('https://graph.facebook.com/' . config('services.facebook.graph_version') . '/me/accounts', [
            'access_token' => $token,
        ])->json('data', []);

        // Página a diagnosticar: --page > FACEBOOK_PAGE_ID > 1.ª de me/accounts.
        $explicitPageId = $this->option('page') ?: config('services.facebook.page_id');

        $this->newLine();
        if (empty($pages)) {
            $this->warn('me/accounts veio VAZIO — é o que causa "não foi possível resolver a Página a partir do token fixo".');
            $this->line('Típico de token de Utilizador de Sistema: a Página pertence a um Business e/ou falta a permissão business_management,');
            $this->line('ou a Página não está atribuída ao Utilizador de Sistema. SOLUÇÃO: define FACEBOOK_PAGE_ID com o id da tua Página');
            $this->line('(o código passa a usá-lo diretamente, sem depender de me/accounts).');
            if (!$explicitPageId) {
                $this->newLine();
                $this->error('Sem --page e sem FACEBOOK_PAGE_ID definido — não há Página para testar. Corre de novo com --page=<ID da Página>.');
                return self::FAILURE;
            }
            $this->info("A testar a Página por ID direto: {$explicitPageId} (o mesmo que FACEBOOK_PAGE_ID faria).");
        } else {
            $this->info('Páginas visíveis (' . count($pages) . '):');
            foreach ($pages as $page) {
                $tasks = implode('/', $page['tasks'] ?? []);
                $podePublicar = in_array('CREATE_CONTENT', $page['tasks'] ?? [], true) ? 'PODE publicar' : 'SEM permissão de publicar';
                $this->line("  • {$page['name']} (id {$page['id']}) — {$podePublicar} [tasks: {$tasks}]");
            }
        }

        // 4) Inspeciona a Página (explícita, ou a 1.ª de me/accounts): token da
        //    Página, estado de publicação e últimas publicações.
        if (!empty($pages)) {
            $page = $explicitPageId
                ? (collect($pages)->firstWhere('id', $explicitPageId) ?? $pages[0])
                : $pages[0];
            $pageId = $page['id'];
            $pageToken = $page['access_token'] ?? $token;
        } else {
            // Sem me/accounts: usa a página explícita com o próprio token de sistema.
            $pageId = $explicitPageId;
            $pageToken = $token;
        }

        $info = Http::get('https://graph.facebook.com/' . config('services.facebook.graph_version') . "/{$pageId}", [
            'fields' => 'name,is_published,link',
            'access_token' => $pageToken,
        ])->json();

        $this->newLine();
        if (array_key_exists('is_published', $info)) {
            $pub = $info['is_published'];
            $this->line('Página "' . ($info['name'] ?? $pageId) . '" publicada/visível: ' . ($pub ? 'SIM' : 'NÃO'));
            if (!$pub) {
                $this->warn('A Página está NÃO PUBLICADA → os posts via API são aceites (200) mas NÃO ficam visíveis. Publica a Página nas Definições da Página.');
            }
            if (!empty($info['link'])) {
                $this->line('Link: ' . $info['link']);
            }
        }

        $feed = Http::get('https://graph.facebook.com/' . config('services.facebook.graph_version') . "/{$pageId}/feed", [
            'fields' => 'id,message,created_time,permalink_url',
            'limit' => 5,
            'access_token' => $pageToken,
        ])->json();

        $this->newLine();
        if (isset($feed['error'])) {
            $this->warn('Não consegui ler o feed da Página: ' . ($feed['error']['message'] ?? 'erro.'));
        } else {
            $posts = $feed['data'] ?? [];
            $this->info('Últimas publicações na Página (' . count($posts) . '):');
            foreach ($posts as $post) {
                $msg = \Illuminate\Support\Str::limit($post['message'] ?? '(sem texto)', 60);
                $this->line("  • {$post['created_time']} — {$msg}");
                if (!empty($post['permalink_url'])) {
                    $this->line('    ' . $post['permalink_url']);
                }
            }
            if (empty($posts)) {
                $this->warn('O feed está vazio — nenhuma publicação na Página (apesar dos logs de "Publicado").');
            }
        }

        // 5) Teste de publicação opcional: mostra a resposta crua do Facebook.
        if ($this->option('post-test')) {
            $msg = 'Teste Mahungu ' . now()->toDateTimeString();
            $res = Http::post('https://graph.facebook.com/' . config('services.facebook.graph_version') . "/{$pageId}/feed", [
                'message' => $msg,
                'access_token' => $pageToken,
            ]);
            $this->newLine();
            $this->line('POST de teste → HTTP ' . $res->status());
            $this->line('Resposta crua: ' . $res->body());
            if ($res->successful() && $res->json('id')) {
                $this->info('O Facebook devolveu um id de post: ' . $res->json('id') . ' — confirma se aparece na Página.');
            }
        }

        return self::SUCCESS;
    }
}
