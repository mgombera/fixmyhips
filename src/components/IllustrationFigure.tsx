import Image from "next/image";
import type { Illustration } from "@/content";

export function IllustrationFigure({ ill, className = "" }: { ill: Illustration; className?: string }) {
  return (
    <figure className={`m-0 flex flex-col gap-1 ${className}`}>
      <div className="relative aspect-[3/2] overflow-hidden rounded-lg bg-bg">
        <Image src={ill.src} alt={ill.alt} fill sizes="(min-width: 768px) 45vw, 100vw" className="object-cover" />
      </div>
      <figcaption className="text-xs text-muted">Illustration</figcaption>
    </figure>
  );
}
