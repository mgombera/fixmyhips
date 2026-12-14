import type { Metadata } from "next";
import Link from "next/link";
import { HOME_CARE, ILLUSTRATIONS, MEDICATION_NOTICE, MEDICATION_TIPS, STANDARD_MEDICATIONS } from "@/content";
import { Bullets, Card, Container, PageHeader, SectionTitle } from "@/components/ui";
import { AlertIcon } from "@/components/icons";
import { IllustrationFigure } from "@/components/IllustrationFigure";
import { routeInfo } from "@/lib/routes";

const r = routeInfo("/after/care");
export const metadata: Metadata = { title: r.title, description: r.summary, alternates: { canonical: "/after/care" } };

// Shorter labels for the jump menu; the section headings keep their full titles.
const NAV_LABEL: Record<string, string> = {
  "avoid-8-weeks": "8-week cautions",
  work: "Work or school",
  "follow-up": "Post-op visit",
};

export default function CarePage() {
  return (
    <Container className="py-10">
      <PageHeader eyebrow="After surgery" title="Home care" intro="Dressing, showering, ice, brace, activity, driving, work and medications." />

      <p className="mt-6 mb-0 text-sm text-muted">
        Questions about a symptom?{" "}
        <Link href="/after/when-to-call" className="font-semibold underline underline-offset-2">
          See when to call
        </Link>
        .
      </p>

      <nav aria-labelledby="on-this-page" className="mt-8 rounded-xl border border-border bg-surface p-4">
        <h2 id="on-this-page" className="m-0 mb-3 text-xs font-bold uppercase tracking-widest text-muted">
          On this page
        </h2>
        <ul className="m-0 grid list-none grid-cols-2 gap-2 p-0 sm:grid-cols-3 lg:grid-cols-6">
          {[...HOME_CARE.map((s) => ({ id: s.id, title: NAV_LABEL[s.id] ?? s.title })), { id: "medications", title: "Medications" }].map((s) => (
            <li key={s.id} className={s.id === "medications" ? "col-span-2 m-0 sm:col-span-1" : "m-0"}>
              <a
                href={`#${s.id}`}
                className="flex min-h-11 items-center justify-center rounded-lg border border-border bg-bg px-3 text-center text-sm font-semibold leading-tight text-text no-underline hover:border-accent hover:text-accent focus-visible:border-accent"
              >
                {s.title}
              </a>
            </li>
          ))}
        </ul>
      </nav>

      <div className="mt-6 grid gap-4 md:grid-cols-2">
        {HOME_CARE.map((s) => (
          <Card key={s.id} className="flex scroll-mt-4 flex-col gap-3">
            <h2 id={s.id} className="m-0 text-xl font-bold">
              {s.title}
            </h2>
            {ILLUSTRATIONS[s.id] && <IllustrationFigure ill={ILLUSTRATIONS[s.id]} />}
            <Bullets items={s.points} />
          </Card>
        ))}
      </div>

      <section aria-labelledby="medications" className="mt-14 flex scroll-mt-4 flex-col gap-4">
        <SectionTitle id="medications">Medications</SectionTitle>
        <div role="note" className="flex gap-3 rounded-xl border-2 border-accent bg-surface p-4">
          <AlertIcon className="mt-0.5 shrink-0 text-accent" />
          <p className="m-0 text-lg font-semibold">{MEDICATION_NOTICE}</p>
        </div>
        <div className="grid gap-4 md:grid-cols-2">
          <Card className="flex flex-col gap-3">
            <h3 className="m-0 text-xl font-bold">{STANDARD_MEDICATIONS.title}</h3>
            <Bullets items={STANDARD_MEDICATIONS.points} />
          </Card>
          <Card className="flex flex-col gap-3">
            <h3 className="m-0 text-xl font-bold">{MEDICATION_TIPS.title}</h3>
            <Bullets items={MEDICATION_TIPS.points} />
          </Card>
        </div>
      </section>
    </Container>
  );
}
