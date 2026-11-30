"use client";

import { Canvas, useThree } from "@react-three/fiber";
import { OrbitControls, useGLTF } from "@react-three/drei";
import { Suspense, useEffect, useMemo, useRef, useState } from "react";
import * as THREE from "three";
import type { OrbitControls as OrbitControlsImpl } from "three-stdlib";
import L from "./landmarks.json";
import type { PartId, ViewId, Stage } from "./parts";
import { ANCHOR as G_ANCHOR, BARE, MED_MUSCLE, MIN_MUSCLE, SUTURE, buildSoftTissue, isFootprint } from "./glute/gluteTissue";

// Right hip built on CT-derived bone meshes (HuBMAP HRA, Visible Human Male,
// CC BY 4.0) with baked shading. The labrum, cartilage, cam, pincer, capsule and
// anchors are sculpted meshes fitted to the bone from measured landmarks
// (docs/3d/scripts/soft_tissue/). The gluteus medius and minimus, the bare
// footprint and the double-row repair come from glute/gluteTissue.ts, shared
// with gluterepair.com.
// Frame (meters): +Y superior, +Z anterior, lateral of this right hip is -X,
// origin at the femoral head center. The scene is scaled up by S.

const S = 40;
const MODEL_URL = "/models/2026-11-30-hip.glb";

const BONE = "#e8e0cf";
const CARTILAGE = "#9fc6e6";
const LABRUM = "#3aa7f0";
const GRAFT = "#5fcf98";
const TEAR = "#ff4d4d";
const BUMP = "#ff9b57";
const ANCHOR = "#ffffff";
const CAPSULE = "#cdb8f2";

const v = (a: number[]) => new THREE.Vector3(a[0], a[1], a[2]);
const RIM_N = v(L.acetabular_rim.plane_normal).normalize();
const ACET_C = v(L.acetabulum.center);

type PartProps = {
  id: PartId;
  selected: PartId | null;
  onSelect: (id: PartId) => void;
  color: string;
  opacity?: number;
  side?: THREE.Side;
  geometry?: THREE.BufferGeometry;
  position?: THREE.Vector3 | [number, number, number];
  quaternion?: THREE.Quaternion;
  scale?: THREE.Vector3 | [number, number, number];
  children?: React.ReactNode;
  roughness?: number;
  vertexColors?: boolean;
  renderOrder?: number;
  /** Vertex colours carry the full colour (not just shading): use a white base. */
  tinted?: boolean;
};

function Part({ id, selected, onSelect, color, opacity = 1, side, geometry, position, quaternion, scale, children, roughness = 0.62, vertexColors = false, renderOrder, tinted = false }: PartProps) {
  const active = selected === id;
  const [hover, setHover] = useState(false);
  return (
    <mesh
      geometry={geometry}
      renderOrder={renderOrder}
      position={position}
      quaternion={quaternion}
      scale={scale}
      onClick={(e) => {
        e.stopPropagation();
        onSelect(id);
      }}
      onPointerOver={(e) => {
        e.stopPropagation();
        setHover(true);
        document.body.style.cursor = "pointer";
      }}
      onPointerOut={() => {
        setHover(false);
        document.body.style.cursor = "";
      }}
    >
      {children}
      <meshStandardMaterial
        color={tinted ? "#ffffff" : color}
        roughness={roughness}
        metalness={0.02}
        transparent={opacity < 1}
        opacity={opacity}
        depthWrite={opacity >= 1}
        side={side ?? THREE.FrontSide}
        vertexColors={vertexColors}
        emissive={color}
        emissiveIntensity={active ? 0.38 : hover ? 0.18 : 0}
      />
    </mesh>
  );
}

function Bone({ node, ...rest }: Omit<PartProps, "color" | "geometry"> & { node: THREE.Mesh }) {
  return (
    <Part {...rest} color={BONE} geometry={node.geometry} position={node.position} quaternion={node.quaternion} scale={node.scale} roughness={0.75} vertexColors />
  );
}

/** Femur with the gluteus footprint painted orange (bare bone), keeping the baked shading. */
function footprintFemur(node: THREE.Mesh) {
  const g = node.geometry.clone();
  const P = g.attributes.position;
  const shade = g.attributes.color;
  node.updateMatrix();
  const out = new Float32Array(P.count * 3);
  const bone = new THREE.Color(BONE); // three.js stores colours in linear space already
  const bare = new THREE.Color(BARE);
  const q = new THREE.Vector3();
  for (let i = 0; i < P.count; i++) {
    q.fromBufferAttribute(P, i).applyMatrix4(node.matrix);
    const c = isFootprint(q) ? bare : bone;
    const k = shade ? shade.getX(i) : 1;
    out[i * 3] = c.r * k;
    out[i * 3 + 1] = c.g * k;
    out[i * 3 + 2] = c.b * k;
  }
  g.setAttribute("color", new THREE.BufferAttribute(out, 3));
  return g;
}

/** A sculpted mesh from the model file, placed with its node transform. */
function Mesh({ node, ...rest }: Omit<PartProps, "geometry"> & { node: THREE.Mesh }) {
  return <Part {...rest} geometry={node.geometry} position={node.position} quaternion={node.quaternion} scale={node.scale} />;
}

function Scene({
  selected,
  onSelect,
  stage,
  showGlute,
  graft,
  hideFemur,
}: {
  selected: PartId | null;
  onSelect: (id: PartId) => void;
  stage: Stage;
  showGlute: boolean;
  graft: boolean;
  hideFemur: boolean;
}) {
  const { nodes } = useGLTF(MODEL_URL, false, true) as unknown as { nodes: Record<string, THREE.Mesh> };
  const p = { selected, onSelect };

  // Gluteus medius and minimus with their tendons, and the double-row repair (built only when shown).
  const glute = useMemo(() => (showGlute ? buildSoftTissue(nodes.pelvis, nodes.femur) : null), [showGlute, nodes]);
  const bareFemur = useMemo(() => (showGlute ? footprintFemur(nodes.femur) : null), [showGlute, nodes]);
  const gm = glute ? (stage === "before" ? glute.before : glute.after) : null;

  return (
    <group scale={S}>
      <Bone {...p} id="pelvis" node={nodes.pelvis} />
      {!hideFemur &&
        (bareFemur && stage === "before" ? (
          <Part {...p} id="femur" color={BONE} geometry={bareFemur} position={nodes.femur.position} quaternion={nodes.femur.quaternion} scale={nodes.femur.scale} roughness={0.75} vertexColors tinted />
        ) : (
          <Bone {...p} id="femur" node={nodes.femur} />
        ))}

      <Mesh {...p} id="cartilage" color={CARTILAGE} node={nodes.cartilage_acetabulum} roughness={0.35} opacity={0.92} />
      {!hideFemur && <Mesh {...p} id="cartilage" color={CARTILAGE} node={nodes.cartilage_femoral} roughness={0.35} opacity={0.6} />}

      {stage === "before" ? (
        <>
          <Mesh {...p} id="labrum" color={LABRUM} node={nodes.labrum_intact} roughness={0.45} />
          <Mesh {...p} id="labrum" color={TEAR} node={nodes.labrum_tear} roughness={0.5} />
          <Mesh {...p} id="pincer" color={BUMP} node={nodes.pincer} />
          {!hideFemur && <Mesh {...p} id="cam" color={BUMP} node={nodes.cam} />}
        </>
      ) : (
        <>
          <Mesh {...p} id="labrum" color={graft ? GRAFT : LABRUM} node={nodes.labrum_repaired} roughness={0.45} />
          <Mesh {...p} id="labrum" color={ANCHOR} node={nodes.anchors} roughness={0.3} />
          <Mesh {...p} id="labrum" color={ANCHOR} node={nodes.sutures} roughness={0.4} />
        </>
      )}

      {!hideFemur && <Mesh {...p} id="capsule" color={CAPSULE} node={nodes.capsule} opacity={0.22} side={THREE.DoubleSide} renderOrder={5} />}

      {glute && gm && (
        <>
          <Part {...p} id="gluteus-medius" color={MIN_MUSCLE} geometry={gm.min.geometry} roughness={0.5} vertexColors tinted />
          <Part {...p} id="gluteus-medius" color={MED_MUSCLE} geometry={gm.med.geometry} roughness={0.5} vertexColors tinted renderOrder={1} />
          {stage === "after" && (
            <>
              {[...glute.knots, ...glute.anchors].map((a, i) => (
                <Part key={i} {...p} id="gluteus-medius" color={G_ANCHOR} position={a}>
                  <sphereGeometry args={[0.0017, 16, 12]} />
                </Part>
              ))}
              {glute.sutures.map((g, i) => (
                <Part key={`s${i}`} {...p} id="gluteus-medius" color={SUTURE} geometry={g} roughness={0.4} />
              ))}
            </>
          )}
        </>
      )}
    </group>
  );
}

// Camera presets in scaled scene units (target near the joint).
const TARGET: [number, number, number] = [-0.4, 0.6, 0];
const VIEWS: Record<ViewId, { pos: [number, number, number]; target: [number, number, number] }> = {
  front: { pos: [-0.8, 1.2, 18.5], target: TARGET },
  side: { pos: [-18.5, 1.2, 2.5], target: TARGET },
  inside: {
    pos: RIM_N.clone().multiplyScalar(S * 0.15).add(ACET_C.clone().multiplyScalar(S)).toArray() as [number, number, number],
    target: ACET_C.clone().multiplyScalar(S).toArray() as [number, number, number],
  },
};

function CameraRig({ view, controls }: { view: ViewId; controls: React.RefObject<OrbitControlsImpl | null> }) {
  const { camera } = useThree();
  useEffect(() => {
    const vw = VIEWS[view];
    camera.position.set(...vw.pos);
    controls.current?.target.set(...vw.target);
    controls.current?.update();
  }, [view, camera, controls]);
  return null;
}

export default function HipModel3D({
  selected,
  onSelect,
  stage,
  view,
  showGlute,
  graft,
  hideFemur,
  autoRotate,
}: {
  selected: PartId | null;
  onSelect: (id: PartId) => void;
  stage: Stage;
  view: ViewId;
  showGlute: boolean;
  graft: boolean;
  hideFemur: boolean;
  autoRotate: boolean;
}) {
  const controls = useRef<OrbitControlsImpl | null>(null);
  return (
    <Canvas camera={{ position: VIEWS.front.pos, fov: 38, near: 0.05, far: 200 }} dpr={[1, 2]} gl={{ antialias: true, preserveDrawingBuffer: true }} aria-hidden="true">
      <color attach="background" args={["#0c1124"]} />
      <hemisphereLight args={["#ffffff", "#3a4366", 0.75]} />
      <directionalLight position={[-6, 8, 10]} intensity={1.7} />
      <directionalLight position={[8, -2, -6]} intensity={0.5} />
      <Suspense fallback={null}>
        <Scene selected={selected} onSelect={onSelect} stage={stage} showGlute={showGlute} graft={graft} hideFemur={hideFemur} />
      </Suspense>
      <OrbitControls ref={controls} makeDefault enablePan={false} minDistance={1.5} maxDistance={25} autoRotate={autoRotate} autoRotateSpeed={0.5} />
      <CameraRig view={view} controls={controls} />
    </Canvas>
  );
}

useGLTF.preload(MODEL_URL, false, true);
