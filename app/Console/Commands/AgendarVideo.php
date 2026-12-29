<?php

namespace App\Console\Commands;

use App\Models\ScheduledPost;
use App\Models\User;
use Illuminate\Console\Command;
use Illuminate\Support\Carbon;
use Illuminate\Support\Facades\Storage;
use Illuminate\Support\Str;

/** Põe na agenda um vídeo feito com video/render.mjs, com a legenda da história. */
class AgendarVideo extends Command
{
    protected $signature = 'mahungu:agendar-video
        {historia : ficheiro video/historias/<chave>.json}
        {video : ficheiro .mp4 já feito}
        {--em= : data e hora de Maputo, ex.: "2026-12-30 18:00"}
        {--para=instagram,facebook : redes, separadas por vírgula}
        {--utilizador= : email do dono do agendamento}';

    protected $description = 'Agenda um vídeo vertical para o Instagram e o Facebook.';

    public function handle(): int
    {
        $historia = json_decode((string) @file_get_contents($this->argument('historia')), true);
        $video = $this->argument('video');
        $redes = array_values(array_filter(array_map('trim', explode(',', $this->option('para')))));
        $user = User::where('email', (string) $this->option('utilizador'))->first();
        try {
            $em = $this->option('em') ? Carbon::parse($this->option('em'), 'Africa/Maputo') : null;
        } catch (\Throwable) {
            $em = null;
        }

        $erro = match (true) {
            empty($historia['legenda']) => 'A história não existe ou não tem legenda.',
            !is_file($video) || mime_content_type($video) !== 'video/mp4' => 'O vídeo não existe ou não é .mp4.',
            !$redes || array_diff($redes, ['instagram', 'facebook']) => 'Por agora o vídeo só sai no instagram e no facebook.',
            !$em || $em->isPast() => 'Indica em --em uma data futura.',
            !$user => 'Indica em --utilizador o email de uma conta do Studio.',
            default => null,
        };
        if ($erro) {
            $this->error($erro);
            return self::FAILURE;
        }

        $caminho = 'scheduled/' . Str::uuid() . '.mp4';
        $opcoes = array_filter(['visibility' => config('filesystems.media_visibility')]);
        $fluxo = fopen($video, 'rb');
        $ok = Storage::disk(config('filesystems.media_disk'))->writeStream($caminho, $fluxo, $opcoes);
        if (is_resource($fluxo)) {
            fclose($fluxo);
        }
        if (!$ok) {
            $this->error('Não consegui guardar o vídeo no armazenamento.');
            return self::FAILURE;
        }

        $post = ScheduledPost::create([
            'user_id' => $user->id,
            'content' => $historia['legenda'],
            'platforms' => $redes,
            'media_path' => $caminho,
            'media_type' => 'reel',
            'scheduled_at' => $em->utc(),
            'status' => 'pending',
            'metadata' => ['noticia' => $historia['chave'] ?? null],
        ]);
        $this->info("Vídeo agendado (n.º {$post->id}) para {$this->option('em')}, hora de Maputo: " . implode(', ', $redes));

        return self::SUCCESS;
    }
}
