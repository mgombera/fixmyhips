import type { Metadata } from "next";
import Image from "next/image";
import { ANATOMY_VIDEO, VIDEO_NOTICE, approvedVideos, UPSCALED_PHOTOS } from "@/content";
import { AnatomyVideo } from "@/components/AnatomyVideo";
import { VideoPlayer } from "@/components/VideoPlayer";
import { Container, SectionTitle } from "@/components/ui";
import { routeInfo } from "@/lib/routes";

const r = routeInfo("/videos");
export const metadata: Metadata = { title: r.title, description: r.summary, alternates: { canonical: "/videos" } };

export default function VideosPage() {
  const videos = approvedVideos();
  const fromDr = videos.filter((v) => v.source === "dr-gombera");

  return (
    <>
      <section className="relative isolate overflow-hidden">
        <Image src={UPSCALED_PHOTOS.operatingRoom} alt="" fill sizes="100vw" quality={55} className="-z-10 object-cover object-[50%_25%] opacity-30" />
        <div className="absolute inset-0 -z-10 bg-gradient-to-t from-bg via-bg/80 to-bg/40" />
        <Container className="flex flex-col gap-3 py-14">
          <p className="m-0 text-sm font-semibold uppercase tracking-widest text-muted">Watch</p>
          <h1 className="m-0 font-display text-6xl font-extrabold uppercase leading-[0.9] sm:text-8xl">Videos</h1>
          <p className="m-0 max-w-2xl text-lg">
            A patient&apos;s story, Hip Arthroscopy explained and a look inside the operating room.
          </p>
        </Container>
      </section>
      <Container className="flex flex-col gap-12 py-10">
        <p role="note" className="m-0 rounded-xl border border-accent bg-surface p-4 font-semibold">
          {VIDEO_NOTICE}
        </p>

        <section aria-labelledby="anatomy" className="flex flex-col gap-4">
          <SectionTitle id="anatomy">{ANATOMY_VIDEO.title}</SectionTitle>
          <div className="max-w-3xl">
            <AnatomyVideo />
          </div>
          <p className="m-0 max-w-3xl">{ANATOMY_VIDEO.note}</p>
        </section>

        <section aria-labelledby="dr" className="flex flex-col gap-4">
          <SectionTitle id="dr">From Dr. Gombera</SectionTitle>
          <div className="grid gap-4 md:grid-cols-3">
            {fromDr.map((v) => (
              <div key={v.id} className="flex flex-col gap-2">
                <VideoPlayer video={v} />
                {v.summary && <p className="m-0">{v.summary}</p>}
              </div>
            ))}
          </div>
        </section>
      </Container>
    </>
  );
}
