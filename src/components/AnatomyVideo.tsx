import { ANATOMY_VIDEO, VIDEO_CAPTION } from "@/content";

// Self-hosted video: a native player, nothing loaded from another site.
// The captions are burned into the picture; the track carries the same text
// for screen readers and for players that show their own captions.
const FILE = "/videos/2026-12-13-hip-impingement-anatomy";

export function AnatomyVideo() {
  const v = { ...ANATOMY_VIDEO, src: `${FILE}.mp4`, captions: `${FILE}.vtt`, poster: `${FILE}-poster.jpg` };
  return (
    <div>
      <video
        controls
        playsInline
        preload="none"
        poster={v.poster}
        aria-label={v.title}
        className="aspect-video w-full rounded-lg border border-border bg-[#0c1124]"
      >
        <source src={v.src} type="video/mp4" />
        <track kind="captions" src={v.captions} srcLang="en" label="English" />
      </video>
      <p className="m-0 mt-1.5 text-xs text-muted">{VIDEO_CAPTION}</p>
    </div>
  );
}
