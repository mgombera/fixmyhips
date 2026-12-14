// Recovery illustrations (Higgsfield drafts, 12/13/2026). PREVIEW ONLY: these
// load from Higgsfield's storage through Vercel's image optimizer. Before
// merging, the approved files must be copied into public/images/illustrations/.

const HF = "https://d8j0ntlcm91z4.cloudfront.net/user_3A8zpXJp1QabNMiE8qCFXAY7OGP";

export type Illustration = { src: string; alt: string };

/** Keyed by the id of the section or checklist item it sits in. */
export const ILLUSTRATIONS: Record<string, Illustration> = {
  brace: {
    src: `${HF}/hf_20261214_010200_6216bc28-0604-4e9c-bec8-85e1cf50b162.png`,
    alt: "A person walking with crutches and a hinged hip brace, putting only light weight on the operated leg.",
  },
  ice: {
    src: `${HF}/hf_20261214_010201_157a97ee-e149-494e-a407-05dacbc382b9.png`,
    alt: "A person resting on a couch with the leg raised on pillows and a cold therapy pad on the hip.",
  },
  "avoid-8-weeks": {
    src: `${HF}/hf_20261214_010201_52b86afe-1d85-4034-b608-542534cef618.png`,
    alt: "A person sleeping on their back.",
  },
  work: {
    src: `${HF}/hf_20261214_010159_dc001743-162d-4c5a-8b8b-f19bd73e1d6c.png`,
    alt: "A person sitting upright in a firm, high chair with the hip brace on, working on a laptop, crutches nearby.",
  },
  driving: {
    src: `${HF}/hf_20261214_010200_e6768aad-ea02-46ad-a7b4-6a10d42fd853.png`,
    alt: "A person riding home in the passenger seat while a friend drives.",
  },
  activity: {
    src: `${HF}/hf_20261214_010200_48f2bd6a-e166-4acd-a61d-d6a70db5138d.png`,
    alt: "A physical therapist gently guiding a patient's hip on a treatment table.",
  },
  bathing: {
    src: `${HF}/hf_20261214_010201_09df9c41-dea7-4483-aeb0-49c18f070848.png`,
    alt: "A person covering the hip incisions with a waterproof bandage before a shower, the brace set aside.",
  },
  "home-setup": {
    src: `${HF}/hf_20261214_010203_f9224290-c1d5-4ba8-8b23-636a710ef3e9.png`,
    alt: "A living room set up for recovery: a couch with pillows to raise the leg, an ice machine and a clear walkway.",
  },
};

/** Upscaled real photos (preview only, same rule as above). */
export const UPSCALED_PHOTOS = {
  headshot: `${HF}/hf_20261214_010347_9d7e17dd-761c-4a9d-92ce-73834199e06d.png`,
  operatingRoom: `${HF}/hf_20261214_010349_c5b1736e-ff9d-4777-b0e0-a304ad36805b.png`,
  hospital: `${HF}/hf_20261214_010350_6729379b-67b2-4361-80e5-9a84e511e6a3.png`,
};
