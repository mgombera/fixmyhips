// Self-hosted video: a native player, nothing loaded from another site.
// The captions are burned into the picture; the track carries the same text
// for screen readers and for players that show their own captions.
// `file` is the path without extension: <file>.mp4, <file>.vtt and <file>-poster.jpg.
export function HostedVideo({ file, title }: { file: string; title: string }) {
  return (
    <div>
      <video
        controls
        playsInline
        preload="none"
        poster={`${file}-poster.jpg`}
        aria-label={title}
        className="aspect-video w-full rounded-lg border border-border bg-[#0c1124]"
      >
        <source src={`${file}.mp4`} type="video/mp4" />
        <track kind="captions" src={`${file}.vtt`} srcLang="en" label="English" />
      </video>
    </div>
  );
}
