export type PartId = "labrum" | "cartilage" | "cam" | "pincer" | "capsule" | "gluteus-medius" | "femur" | "pelvis";
export type ViewId = "front" | "side" | "inside" | "motion";
export type Stage = "before" | "after";

/** Motion shown on the 3D page (the FADIR position): flexion to 90 degrees, then adduction to 20 and internal rotation to 30 degrees. */
export const FLEX_MAX = 90;
export const IR_MAX = 30;
export const ADD_MAX = 20;
const FLEX_SHARE = 0.6; // the first 60% of the motion is flexion, the rest internal rotation
export function poseAt(p: number) {
  const flex = FLEX_MAX * Math.min(1, p / FLEX_SHARE);
  const k = Math.max(0, (p - FLEX_SHARE) / (1 - FLEX_SHARE));
  return { flex, ir: IR_MAX * k, add: ADD_MAX * k };
}

/** Caption for the motion, by stage and position (0 to 1). Wording follows the approved anatomy text. */
export function motionCaption(stage: Stage, p: number) {
  if (p <= 0) return "Press Play to bend the hip up, bring it across the body and turn it inward, the motion that brings on impingement.";
  if (p < 0.6) return "Bending the hip up (flexion).";
  if (p < 0.9) return "Bringing the hip across the body and turning it inward (adduction and internal rotation).";
  return stage === "before"
    ? "The cam bump meets the front and top of the socket rim and pinches the labrum (red), where tears usually happen. Repeated pinching damages the labrum and cartilage."
    : "After osteoplasty the reshaped bone clears the rim, so the hip turns without pinching the labrum.";
}

/** Parts with patient text in content/learn.ts (ANATOMY), in list order. */
export const EXPLAINED: PartId[] = ["labrum", "cartilage", "cam", "pincer", "capsule", "gluteus-medius"];

export const BONE_TEXT: Record<"femur" | "pelvis", { title: string; text: string }> = {
  femur: { title: "Femur", text: "The thigh bone. Its ball (femoral head) fits into the socket of the pelvis." },
  pelvis: { title: "Pelvis and socket", text: "The socket of the hip (acetabulum) is part of the pelvis." },
};

export const STAGE_NOTE: Record<Stage, Record<PartId, string | null>> = {
  before: {
    labrum: "Shown torn (red) at the rim of the socket.",
    cartilage: null,
    cam: "Shown in orange at the junction of the ball and neck.",
    pincer: "Shown in orange as extra rim coverage.",
    capsule: null,
    "gluteus-medius": "Shown torn and pulled up from the bone (red ends), leaving the attachment bare (orange).",
    femur: null,
    pelvis: null,
  },
  after: {
    labrum: "Shown repaired to the rim with anchors and sutures (white) around the labrum.",
    cartilage: null,
    cam: "Reshaped during surgery, so it no longer shows.",
    pincer: "Reshaped during surgery, so it no longer shows.",
    capsule: null,
    "gluteus-medius": "Shown reattached to the bone with anchors (white) and crossing sutures (blue).",
    femur: null,
    pelvis: null,
  },
};
