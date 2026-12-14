"use client";

import dynamic from "next/dynamic";
import { useEffect, useRef, useState } from "react";
import { ANATOMY } from "@/content";
import { useHydrated } from "@/lib/profile";
import {
  BONE_TEXT,
  EXPLAINED,
  STAGE_NOTE,
  motionCaption,
  poseAt,
} from "./parts";
import type { PartId, Stage, ViewId } from "./parts";
import { Hip2D } from "./Hip2D";

const HipModel3D = dynamic(() => import("./HipModel3D"), {
  ssr: false,
  loading: () => (
    <div className="flex h-full items-center justify-center text-muted">
      Loading 3D model...
    </div>
  ),
});

function webglAvailable(): boolean {
  try {
    const c = document.createElement("canvas");
    return Boolean(c.getContext("webgl2") || c.getContext("webgl"));
  } catch {
    return false;
  }
}

function Toggle<T extends string>({
  label,
  value,
  options,
  onChange,
}: {
  label: string;
  value: T;
  options: { value: T; label: string }[];
  onChange: (v: T) => void;
}) {
  return (
    <div
      role="group"
      aria-label={label}
      className="inline-flex flex-wrap rounded-lg border border-border p-0.5"
    >
      {options.map((o) => (
        <button
          key={o.value}
          type="button"
          aria-pressed={value === o.value}
          onClick={() => onChange(o.value)}
          className={`min-h-11 rounded-md px-3 text-sm font-semibold uppercase tracking-wide ${
            value === o.value
              ? "bg-accent text-accent-ink"
              : "text-muted hover:text-text"
          }`}
        >
          {o.label}
        </button>
      ))}
    </div>
  );
}

export function HipExplorer() {
  const hydrated = useHydrated();
  const [selected, setSelected] = useState<PartId | null>("labrum");
  const [stage, setStage] = useState<Stage>("before");
  const [view, setView] = useState<ViewId>("front");
  const [mode, setMode] = useState<"3d" | "2d" | null>(null);
  const [reducedMotion, setReducedMotion] = useState(false);
  const [hideFemur, setHideFemur] = useState(false);
  const [motion, setMotion] = useState(0);
  const [playing, setPlaying] = useState(false);
  const raf = useRef<number | null>(null);

  const MOTION_MS = 5000;
  const stop = () => {
    if (raf.current !== null) cancelAnimationFrame(raf.current);
    raf.current = null;
    setPlaying(false);
  };
  const play = () => {
    stop();
    setHideFemur(false);
    setView("motion");
    if (reducedMotion) {
      setMotion(1);
      return;
    }
    const from = motion >= 1 ? 0 : motion;
    const t0 = performance.now() - from * MOTION_MS;
    setPlaying(true);
    const step = (t: number) => {
      const p = Math.min(1, (t - t0) / MOTION_MS);
      setMotion(p);
      if (p < 1) raf.current = requestAnimationFrame(step);
      else stop();
    };
    raf.current = requestAnimationFrame(step);
  };
  useEffect(
    () => () => {
      if (raf.current !== null) cancelAnimationFrame(raf.current);
    },
    [],
  );
  const pose = poseAt(motion);

  useEffect(() => {
    setMode(webglAvailable() ? "3d" : "2d");
    setReducedMotion(
      window.matchMedia("(prefers-reduced-motion: reduce)").matches,
    );
  }, []);

  // The model shows the standard procedure only (the revision and glute repair views were removed 12/13/2026).
  const parts = EXPLAINED.filter((id) => id !== "gluteus-medius");
  const info =
    selected === "femur" || selected === "pelvis"
      ? { title: BONE_TEXT[selected].title, points: [BONE_TEXT[selected].text] }
      : ANATOMY.find((a) => a.id === selected);
  const note = selected ? STAGE_NOTE[stage][selected] : null;

  return (
    <div className="flex flex-col gap-5">
      <div className="flex flex-wrap gap-3">
        <Toggle
          label="Before or after surgery"
          value={stage}
          onChange={setStage}
          options={[
            { value: "before", label: "Before surgery" },
            { value: "after", label: "After surgery" },
          ]}
        />
        {mode === "3d" && (
          <Toggle
            label="Camera view"
            value={view}
            onChange={(vw) => {
              setView(vw);
              setHideFemur(vw === "inside");
            }}
            options={[
              { value: "front", label: "Front" },
              { value: "side", label: "Side" },
              { value: "inside", label: "Inside the joint" },
            ]}
          />
        )}
      </div>
      <div className="flex flex-wrap items-center gap-x-6 gap-y-2 text-sm">
        {mode === "3d" && (
          <label className="flex min-h-11 items-center gap-2 font-semibold">
            <input
              type="checkbox"
              checked={hideFemur}
              onChange={(e) => setHideFemur(e.target.checked)}
              className="h-5 w-5 accent-[var(--accent)]"
            />
            Hide the femur to see into the socket
          </label>
        )}
      </div>

      <div className="grid gap-5 lg:grid-cols-[1fr_22rem]">
        <div className="flex flex-col gap-4">
          <div
            role="img"
            aria-label={`Model of a right hip, ${stage} surgery${motion > 0 ? `, flexion ${Math.round(pose.flex)} degrees, adduction ${Math.round(pose.add)} degrees and internal rotation ${Math.round(pose.ir)} degrees` : ""}. Use the list of parts to explore.`}
            className="relative h-[420px] overflow-hidden rounded-xl border border-border bg-[#0c1124] sm:h-[540px]"
          >
            {!hydrated || mode === null ? null : mode === "3d" ? (
              <HipModel3D
                selected={selected}
                onSelect={setSelected}
                stage={stage}
                view={view}
                showGlute={false}
                graft={false}
                hideFemur={hideFemur}
                autoRotate={!reducedMotion && selected === null && motion === 0}
                motion={motion}
              />
            ) : (
              <Hip2D selected={selected} onSelect={setSelected} stage={stage} />
            )}
            {mode === "3d" && (
              <p className="pointer-events-none absolute right-3 bottom-2 left-3 m-0 text-center text-xs text-[#a3adc2]">
                Drag to rotate · pinch or scroll to zoom · tap a part
              </p>
            )}
          </div>
          {mode === "3d" && (
            <div
              role="group"
              aria-labelledby="motion-label"
              className="flex flex-col gap-3 rounded-xl border border-border bg-surface p-4"
            >
              <div className="flex flex-wrap items-center gap-3">
                <span
                  id="motion-label"
                  className="text-xs font-bold uppercase tracking-widest text-muted"
                >
                  Movement
                </span>
                <button
                  type="button"
                  onClick={playing ? stop : play}
                  className="inline-flex min-h-11 items-center gap-2 rounded-md bg-accent px-4 font-bold text-accent-ink"
                >
                  <span aria-hidden="true">{playing ? "❚❚" : "▶"}</span>
                  {playing ? "Pause" : motion >= 1 ? "Replay" : "Play"}
                </button>
                {motion > 0 && !playing && (
                  <button
                    type="button"
                    onClick={() => setMotion(0)}
                    className="min-h-11 rounded-md border border-border px-4 font-semibold text-text hover:border-accent"
                  >
                    Reset
                  </button>
                )}
              </div>
              <label className="flex flex-col gap-1 text-sm font-semibold">
                <span>
                  Hip position: flexion {Math.round(pose.flex)}°, internal
                  rotation {Math.round(pose.ir)}°
                </span>
                <input
                  type="range"
                  min={0}
                  max={100}
                  step={1}
                  value={Math.round(motion * 100)}
                  onChange={(e) => {
                    stop();
                    if (motion === 0) setView("motion");
                    setHideFemur(false);
                    setMotion(Number(e.target.value) / 100);
                  }}
                  aria-valuetext={`Flexion ${Math.round(pose.flex)} degrees, adduction ${Math.round(pose.add)} degrees, internal rotation ${Math.round(pose.ir)} degrees`}
                  className="h-11 w-full accent-[var(--accent)]"
                />
              </label>
              <p
                aria-live="polite"
                className={`m-0 ${motion >= 0.9 ? "font-semibold text-accent" : "text-muted"}`}
              >
                {motionCaption(stage, motion)}
              </p>
            </div>
          )}
        </div>

        <div className="flex flex-col gap-4">
          <div
            role="group"
            aria-label="Parts of the hip"
            className="flex flex-wrap gap-2"
          >
            {[...parts, "femur" as const, "pelvis" as const].map((id) => {
              const t =
                id === "femur" || id === "pelvis"
                  ? BONE_TEXT[id].title
                  : ANATOMY.find((a) => a.id === id)!.title;
              return (
                <button
                  key={id}
                  type="button"
                  aria-pressed={selected === id}
                  onClick={() => setSelected(id)}
                  className={`min-h-11 rounded-full px-4 text-sm font-semibold ${
                    selected === id
                      ? "bg-accent text-accent-ink"
                      : "border border-border text-text hover:border-accent"
                  }`}
                >
                  {t}
                </button>
              );
            })}
          </div>
          <div
            aria-live="polite"
            className="flex flex-col gap-2 rounded-xl border border-border bg-surface p-4"
          >
            {info ? (
              <>
                <h2 className="m-0 font-display text-3xl font-bold uppercase">
                  {info.title}
                </h2>
                {info.points.map((pt) => (
                  <p key={pt} className="m-0">
                    {pt}
                  </p>
                ))}
                {note && (
                  <p className="m-0 text-sm font-semibold text-accent">
                    In the model: {note}
                  </p>
                )}
              </>
            ) : (
              <p className="m-0 text-muted">
                Tap a part of the hip to learn about it.
              </p>
            )}
          </div>
          <p className="m-0 text-xs text-muted">
            A right hip from CT-based anatomy. Labrum, cartilage, capsule and
            tendon are illustrated, not exact. Your surgeon will explain your
            own findings.
          </p>
          <p className="m-0 text-xs text-muted">
            Bone models adapted from the{" "}
            <a
              href="https://github.com/hubmapconsortium/ccf-3d-reference-object-library"
              className="underline"
            >
              HuBMAP Human Reference Atlas 3D Reference Object Library
            </a>{" "}
            (Visible Human Male), licensed{" "}
            <a
              href="https://creativecommons.org/licenses/by/4.0/"
              className="underline"
            >
              CC BY 4.0
            </a>
            ; cropped, merged, simplified and re-centered.
          </p>
        </div>
      </div>
    </div>
  );
}
