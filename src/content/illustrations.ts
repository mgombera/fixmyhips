// Recovery illustrations made with Higgsfield (12/13/2026), approved by Dr. Gombera.
const DIR = "/images/illustrations/2026-12-13-recovery";

export type Illustration = { src: string; alt: string };

/** Keyed by the id of the section or checklist item it sits in. */
export const ILLUSTRATIONS: Record<string, Illustration> = {
  brace: {
    src: `${DIR}-brace.jpg`,
    alt: "A person walking with crutches and a hinged hip brace, putting only light weight on the operated leg.",
  },
  ice: {
    src: `${DIR}-ice.jpg`,
    alt: "A person resting on a couch with the leg raised on pillows and a cold therapy pad on the hip.",
  },
  "avoid-8-weeks": {
    src: `${DIR}-sleep.jpg`,
    alt: "A person sleeping on their back.",
  },
  work: {
    src: `${DIR}-sitting.jpg`,
    alt: "A person sitting upright in a firm, high chair with the hip brace on, working on a laptop, crutches nearby.",
  },
  driving: {
    src: `${DIR}-ride-home.jpg`,
    alt: "A person riding home in the passenger seat while a friend drives.",
  },
  activity: {
    src: `${DIR}-therapy.jpg`,
    alt: "A physical therapist gently guiding a patient's hip on a treatment table.",
  },
  bathing: {
    src: `${DIR}-shower.jpg`,
    alt: "A person covering the hip incisions with a waterproof bandage before a shower, the brace set aside.",
  },
  "home-setup": {
    src: `${DIR}-home-setup.jpg`,
    alt: "A living room set up for recovery: a couch with pillows to raise the leg, an ice machine and a clear walkway.",
  },
};

/** Real photos, upscaled with Higgsfield (12/13/2026). */
export const UPSCALED_PHOTOS = {
  headshot: "/images/2026-12-13-headshot-hd.jpg",
  operatingRoom: "/images/2026-12-13-operating-room-hd.jpg",
  hospital: "/images/2026-12-13-hospital-hd.jpg",
};
