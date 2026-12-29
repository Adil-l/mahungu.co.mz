<?php

namespace Tests\Feature;

use App\Jobs\PostToSocialMedia;
use App\Models\ScheduledPost;
use App\Models\User;
use Illuminate\Foundation\Testing\RefreshDatabase;
use Illuminate\Support\Facades\Http;
use Illuminate\Support\Facades\Storage;
use Illuminate\Support\Sleep;
use Tests\TestCase;

class ReelTest extends TestCase
{
    use RefreshDatabase;

    protected function setUp(): void
    {
        parent::setUp();
        Sleep::fake();
        Http::preventStrayRequests();
        Storage::fake('media');
        config([
            'filesystems.media_disk' => 'media',
            'filesystems.media_visibility' => null,
            'services.social.simulate' => false,
            'services.facebook.page_token' => 'tok',
            'services.facebook.page_id' => 'PG',
            'services.facebook.graph_version' => 'v25.0',
        ]);
    }

    private function reel(array $redes): ScheduledPost
    {
        Storage::disk('media')->put('scheduled/v.mp4', 'video');

        return ScheduledPost::create([
            'user_id' => User::factory()->create()->id, 'content' => 'Legenda', 'platforms' => $redes,
            'media_path' => 'scheduled/v.mp4', 'media_type' => 'reel', 'scheduled_at' => now(), 'status' => 'pending',
        ]);
    }

    public function test_reel_sai_no_instagram_e_no_facebook(): void
    {
        Http::fake(function ($r) {
            $u = $r->url();
            return Http::response(match (true) {
                str_contains($u, 'rupload') => ['success' => true],
                str_contains($u, 'video_reels') => $r['upload_phase'] === 'start' ? ['video_id' => 'V1'] : ['success' => true],
                str_ends_with($u, '/media') => ['id' => 'C1'],
                str_ends_with($u, '/media_publish') => ['id' => 'M1'],
                str_contains($u, '/C1') => ['status_code' => 'FINISHED'],
                default => ['id' => 'PG', 'access_token' => 'ptok', 'instagram_business_account' => ['id' => 'IG']],
            });
        });
        $post = $this->reel(['instagram', 'facebook']);
        (new PostToSocialMedia($post))->handle();

        $post->refresh();
        $this->assertSame('posted', $post->status, json_encode($post->error_message));
        $this->assertEquals(['instagram' => 'M1', 'facebook' => 'V1'], $post->metadata['platform_post_ids']);
        Http::assertSent(fn ($r) => str_ends_with($r->url(), 'v25.0/IG/media') && $r['media_type'] === 'REELS' && str_ends_with($r['video_url'], 'v.mp4') && $r['caption'] === 'Legenda');
        Http::assertSent(fn ($r) => str_contains($r->url(), 'rupload') && $r->body() === 'video' && $r->hasHeader('file_size', '5'));
        Http::assertSent(fn ($r) => str_contains($r->url(), 'video_reels') && $r['upload_phase'] === 'finish' && $r['description'] === 'Legenda');
    }

    public function test_falha_no_envio_nao_publica(): void
    {
        Http::fake([
            'rupload.facebook.com/*' => Http::response(['debug_info' => ['message' => 'mau ficheiro']], 400),
            '*video_reels' => Http::response(['video_id' => 'V1']),
            '*' => Http::response(['id' => 'PG', 'access_token' => 'ptok']),
        ]);
        $post = $this->reel(['facebook']);
        (new PostToSocialMedia($post))->handle();

        $this->assertSame('failed', $post->refresh()->status);
        $this->assertStringContainsString('mau ficheiro', $post->error_message['facebook']);
        Http::assertNotSent(fn ($r) => str_contains($r->url(), 'video_reels') && $r['upload_phase'] === 'finish');
    }

    public function test_video_noutra_rede_falha_com_mensagem_clara(): void
    {
        $post = $this->reel(['threads']);
        (new PostToSocialMedia($post))->handle();
        $this->assertSame('failed', $post->refresh()->status);
        $this->assertStringContainsString('Vídeo ainda só sai', $post->error_message['threads']);
    }

    public function test_comando_agenda_na_hora_de_maputo(): void
    {
        $user = User::factory()->create();
        $video = tempnam(sys_get_temp_dir(), 'v');
        file_put_contents($video, "\0\0\0\x18ftypmp42\0\0\0\0mp42isom");
        $dia = now()->addDays(2)->format('Y-m-d');
        $args = ['historia' => base_path('video/historias/viajantes.json'), 'video' => $video, '--utilizador' => $user->email];

        $this->artisan('mahungu:agendar-video', $args + ['--em' => '2020-01-01 10:00'])->assertFailed();
        $this->artisan('mahungu:agendar-video', $args + ['--em' => "$dia 18:00", '--para' => 'tiktok'])->assertFailed();
        $this->assertSame(0, ScheduledPost::count());

        $this->artisan('mahungu:agendar-video', $args + ['--em' => "$dia 18:00"])->assertSuccessful();
        $post = ScheduledPost::sole();
        $this->assertSame("$dia 16:00", $post->scheduled_at->format('Y-m-d H:i'));
        $this->assertSame('reel', $post->media_type);
        Storage::disk('media')->assertExists($post->media_path);
        unlink($video);
    }
}
