import {
  AbsoluteFill,
  CalculateMetadataFunction,
  OffthreadVideo,
  Sequence,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { getVideoMetadata } from "@remotion/media-utils";
import { loadFont } from "@remotion/google-fonts/SpaceGrotesk";
import { CaptionOverlay, WordCaption } from "./components/CaptionOverlay";
import { ChargeBalance } from "./components/schemas/ChargeBalance";
import { ViciousCycle } from "./components/schemas/ViciousCycle";
import { ThoughtFilter } from "./components/schemas/ThoughtFilter";
import { MethodSteps } from "./components/schemas/MethodSteps";
import { T } from "./components/schemas/theme";

const { fontFamily } = loadFont("normal", {
  weights: ["400", "500", "700"],
  subsets: ["latin"],
});
const { fontFamily: fontBold } = loadFont("normal", {
  weights: ["700"],
  subsets: ["latin"],
});

function resolveAsset(src: string): string {
  if (
    src.startsWith("http://") ||
    src.startsWith("https://") ||
    src.startsWith("data:")
  )
    return src;
  const clean = src.replace(/^file:\/\/\/?/, "");
  if (clean.startsWith("/") || /^[A-Za-z]:[\\/]/.test(clean))
    return `file:///${clean.replace(/\\/g, "/")}`;
  return staticFile(clean);
}

type SchemaKind = "S1" | "S2" | "S3" | "S4";
interface Window {
  inSeconds: number;
  outSeconds: number;
}
interface SchemaWindow extends Window {
  kind: SchemaKind;
  // Per-element reveal times, LOCAL seconds from the schema's Sequence start.
  // Shape depends on kind (object for S1/S3/S4, number[] for S2).
  steps?: any;
}
interface SectionChip extends Window {
  text: string;
}

export type LacherPriseProps = {
  videoSrc: string;
  words: WordCaption[];
  schemas: SchemaWindow[];
  sections: SectionChip[];
  openTitle: string;
  openTitleOutSeconds: number;
  endTitle: string;
  endTitleInSeconds: number;
};

const SOURCE_AR = 608 / 864; // width / height of the tightened source

// Smooth 0..1 ramp that is 1 inside [in,out] and ramps over `r` seconds at edges.
function windowFactor(t: number, w: Window, r = 0.5): number {
  if (t <= w.inSeconds - r || t >= w.outSeconds + r) return 0;
  const up = interpolate(t, [w.inSeconds - r, w.inSeconds], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const down = interpolate(t, [w.outSeconds, w.outSeconds + r], [1, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  return Math.min(up, down);
}

const lerp = (a: number, b: number, t: number) => a + (b - a) * t;

const SchemaSwitch: React.FC<{ kind: SchemaKind; steps?: any }> = ({
  kind,
  steps,
}) => {
  if (kind === "S1") return <ChargeBalance fontFamily={fontBold} steps={steps} />;
  if (kind === "S2") return <ViciousCycle fontFamily={fontBold} steps={steps} />;
  if (kind === "S3") return <ThoughtFilter fontFamily={fontBold} steps={steps} />;
  return <MethodSteps fontFamily={fontBold} steps={steps} />;
};

// Punchy 2-line title card, full-frame, transient.
const TitleCard: React.FC<{ text: string; kind: "open" | "end" }> = ({
  text,
  kind,
}) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const lines = text.split("\n");
  const fadeOut = interpolate(
    frame,
    [durationInFrames - 12, durationInFrames - 2],
    [1, 0],
    { extrapolateLeft: "clamp", extrapolateRight: "clamp" }
  );
  return (
    <AbsoluteFill
      style={{
        justifyContent: "center",
        alignItems: "center",
        pointerEvents: "none",
      }}
    >
      <AbsoluteFill
        style={{
          background:
            kind === "open"
              ? "linear-gradient(180deg, rgba(15,23,42,0.55) 0%, rgba(15,23,42,0.15) 45%, rgba(15,23,42,0) 65%)"
              : "linear-gradient(0deg, rgba(15,23,42,0.6) 0%, rgba(15,23,42,0.2) 45%, rgba(15,23,42,0) 70%)",
          opacity: fadeOut,
        }}
      />
      <div
        style={{
          position: "absolute",
          top: kind === "open" ? 150 : undefined,
          bottom: kind === "end" ? 320 : undefined,
          left: 50,
          right: 50,
          textAlign: "center",
          opacity: fadeOut,
        }}
      >
        {lines.map((ln, i) => {
          const s = spring({
            frame: frame - i * 6,
            fps,
            config: { damping: 14, stiffness: 130 },
          });
          const accent = i === 0 && kind === "open";
          return (
            <div
              key={i}
              style={{
                fontFamily: fontBold,
                fontWeight: 700,
                fontSize: accent ? 96 : 64,
                lineHeight: 1.04,
                letterSpacing: "-0.02em",
                color: T.text,
                opacity: s,
                transform: `translateY(${interpolate(s, [0, 1], [40, 0])}px)`,
                textShadow: "0 4px 24px rgba(0,0,0,0.6)",
                background: accent
                  ? `linear-gradient(90deg, ${T.violetSoft}, ${T.pink})`
                  : "none",
                WebkitBackgroundClip: accent ? "text" : undefined,
                WebkitTextFillColor: accent ? "transparent" : undefined,
              }}
            >
              {ln}
            </div>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};

const SectionChipView: React.FC<{ text: string }> = ({ text }) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const enter = spring({ frame, fps, config: { damping: 16, stiffness: 120 } });
  const fadeOut = interpolate(
    frame,
    [durationInFrames - 10, durationInFrames - 2],
    [1, 0],
    { extrapolateLeft: "clamp", extrapolateRight: "clamp" }
  );
  return (
    <div
      style={{
        position: "absolute",
        top: 40,
        left: 40,
        opacity: Math.min(enter, fadeOut),
        transform: `translateX(${interpolate(enter, [0, 1], [-30, 0])}px)`,
        background: `linear-gradient(90deg, ${T.violet}, ${T.pink})`,
        color: T.text,
        fontFamily: fontBold,
        fontWeight: 700,
        fontSize: 30,
        padding: "10px 20px",
        borderRadius: 999,
        boxShadow: `0 6px 22px rgba(0,0,0,0.4)`,
      }}
    >
      {text}
    </div>
  );
};

export const LacherPrise: React.FC<LacherPriseProps> = ({
  videoSrc,
  words,
  schemas,
  sections,
  openTitle,
  openTitleOutSeconds,
  endTitle,
  endTitleInSeconds,
}) => {
  const frame = useCurrentFrame();
  const { fps, width, height } = useVideoConfig();
  const t = frame / fps;
  const src = resolveAsset(videoSrc);

  // PiP factor: 1 when any schema is active.
  const pip = schemas.reduce((m, w) => Math.max(m, windowFactor(t, w)), 0);

  // Foreground video box geometry, lerped between full and pip layouts.
  // Full mode = full-bleed (cover the whole 9:16 frame, no dead bars);
  // PiP mode = small rounded card at the top while a schema plays below.
  const fullW = width; // 1080
  const fullH = height; // 1920 — full bleed
  const fullTop = 0;
  const pipW = 470;
  const pipH = pipW / SOURCE_AR; // ~668
  const pipTop = 70;

  const boxW = lerp(fullW, pipW, pip);
  const boxH = lerp(fullH, pipH, pip);
  const boxTop = lerp(fullTop, pipTop, pip);
  const boxLeft = (width - boxW) / 2;
  const radius = lerp(0, 30, pip);

  return (
    <AbsoluteFill style={{ background: T.bg }}>
      {/* Blurred cover background — fills the 9:16 frame, muted. */}
      <AbsoluteFill>
        <OffthreadVideo
          src={src}
          muted
          style={{
            width: "100%",
            height: "100%",
            objectFit: "cover",
            filter: "blur(28px) brightness(0.45) saturate(1.1)",
            transform: "scale(1.15)",
          }}
        />
        <AbsoluteFill
          style={{
            background: `radial-gradient(circle at 50% 30%, rgba(124,58,237,0.18), rgba(15,23,42,0.55) 70%)`,
          }}
        />
      </AbsoluteFill>

      {/* Foreground speaker video (full or PiP). Carries the audio. */}
      <div
        style={{
          position: "absolute",
          top: boxTop,
          left: boxLeft,
          width: boxW,
          height: boxH,
          borderRadius: radius,
          overflow: "hidden",
          boxShadow: pip > 0.5 ? "0 14px 40px rgba(0,0,0,0.5)" : "none",
          border: pip > 0.5 ? `2px solid ${T.violetSoft}66` : "none",
        }}
      >
        <OffthreadVideo
          src={src}
          style={{ width: "100%", height: "100%", objectFit: "cover" }}
        />
      </div>

      {/* Schemas */}
      {schemas.map((s, i) => {
        const from = Math.round(s.inSeconds * fps);
        const dur = Math.max(1, Math.round((s.outSeconds - s.inSeconds) * fps));
        return (
          <Sequence key={i} from={from} durationInFrames={dur}>
            <SchemaSwitch kind={s.kind} steps={s.steps} />
          </Sequence>
        );
      })}

      {/* Section chips */}
      {sections.map((s, i) => {
        const from = Math.round(s.inSeconds * fps);
        const dur = Math.max(1, Math.round((s.outSeconds - s.inSeconds) * fps));
        return (
          <Sequence key={`c${i}`} from={from} durationInFrames={dur}>
            <SectionChipView text={s.text} />
          </Sequence>
        );
      })}

      {/* Karaoke captions (bottom, always on) */}
      <CaptionOverlay
        words={words}
        wordsPerPage={4}
        fontSize={48}
        color={T.text}
        highlightColor={T.cyan}
        backgroundColor="rgba(15,23,42,0.66)"
        fontFamily={fontFamily}
      />

      {/* Title cards */}
      <Sequence
        from={Math.round(0.25 * fps)}
        durationInFrames={Math.round((openTitleOutSeconds - 0.25) * fps)}
      >
        <TitleCard text={openTitle} kind="open" />
      </Sequence>
      <Sequence from={Math.round(endTitleInSeconds * fps)}>
        <TitleCard text={endTitle} kind="end" />
      </Sequence>
    </AbsoluteFill>
  );
};

export const calculateLacherPriseMetadata: CalculateMetadataFunction<
  LacherPriseProps
> = async ({ props }) => {
  let durationInSeconds = 182;
  try {
    const meta = await getVideoMetadata(resolveAsset(props.videoSrc));
    durationInSeconds = meta.durationInSeconds;
  } catch (e) {
    // fall back to default
  }
  return {
    durationInFrames: Math.max(1, Math.round(durationInSeconds * 30)),
    fps: 30,
    width: 1080,
    height: 1920,
  };
};
