import {
  AbsoluteFill,
  Audio,
  CalculateMetadataFunction,
  Easing,
  OffthreadVideo,
  Sequence,
  interpolate,
  random,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { loadFont } from "@remotion/google-fonts/Anton";
import { loadFont as loadInter } from "@remotion/google-fonts/Inter";

const { fontFamily: display } = loadFont("normal", {
  weights: ["400"],
  subsets: ["latin"],
});
const { fontFamily: body } = loadInter("normal", {
  weights: ["600", "800"],
  subsets: ["latin"],
});

// Sélestat club colors: black + purple.
const C = {
  black: "#08060B",
  purple: "#7B2CBF",
  purpleHot: "#B05CFF",
  white: "#F7F3FF",
};

const FPS = 30;

export interface HypeClip {
  src: string;
  start: number; // video time (s) where the clip begins
  dur: number; // video duration (s)
  srcFrom: number; // offset (s) inside the source file
  // Optional slow-motion window, in local video seconds.
  slowAt?: number;
  slowDur?: number;
  slowRate?: number;
  // Zoom target (normalized 0-1) and peak scale, reached at slowAt (or mid-clip).
  zoomCx?: number;
  zoomCy?: number;
  zoomScale?: number;
  zoomBase?: number; // starting/ending zoom (default 1.04)
  center?: boolean; // pan so the zoom target moves to frame center (wide shots)
  label?: string;
  setTag?: string;
  sourceVolume?: number;
  baseRate?: number; // playback rate outside the slow window
  fx?: boolean; // impact flash/shake (default true)
  badge?: string; // e.g. "x3" fast-forward chip
  counterFrom?: number; // shows rally clock = counterFrom + source seconds elapsed
  caption?: string; // spoken-line subtitle (bottom), e.g. a funny quote from the source audio
  captionAt?: number; // clip-local start (s), default 0
  captionDur?: number; // default: until clip end
  captions?: { text: string; at: number; dur: number }[]; // several timed lines (clip-local seconds)
}

export interface HypeTitle {
  start: number;
  dur: number;
  kind: "intro" | "score" | "outro" | "stamp";
  lines: string[];
}

export interface MusicPart {
  src: string;
  at: number; // video time (s)
  from: number; // music file time (s)
  to: number; // music file time (s)
}

export type SM3HypeProps = {
  clips: HypeClip[];
  titles: HypeTitle[];
  music: MusicPart[];
  totalSeconds: number;
  ducks?: { start: number; dur: number; level?: number }[]; // lower music (video time) so source dialogue is heard
  musicVolume?: number; // default 0.9
};

function resolveAsset(src: string): string {
  if (/^(https?:|data:)/.test(src)) return src;
  const clean = src.replace(/^file:\/\/\/?/, "");
  if (clean.startsWith("/")) return `file://${clean}`;
  return staticFile(clean);
}

const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;
const f = (s: number) => Math.round(s * FPS);

// One clip: normal → slow-mo → normal, with a punch-in zoom toward the action.
const ClipView: React.FC<{ clip: HypeClip }> = ({ clip }) => {
  const frame = useCurrentFrame();
  const t = frame / FPS;
  const src = resolveAsset(clip.src);
  const vol = clip.sourceVolume ?? 0.35;

  const hasSlow = clip.slowAt !== undefined && clip.slowDur && clip.slowRate;
  const a = hasSlow ? clip.slowAt! : clip.dur;
  const sd = hasSlow ? clip.slowDur! : 0;
  const r = hasSlow ? clip.slowRate! : 1;
  const br = clip.baseRate ?? 1;
  const parts = [
    { from: 0, len: a, trim: clip.srcFrom, rate: br, vol: br === 1 ? vol : 0 },
    { from: a, len: sd, trim: clip.srcFrom + a * br, rate: r, vol: 0 },
    {
      from: a + sd,
      len: Math.max(0, clip.dur - a - sd),
      trim: clip.srcFrom + a * br + sd * r,
      rate: br,
      vol: br === 1 ? vol : 0,
    },
  ].filter((p) => p.len > 0.01);

  // Zoom curve: slow drift in, hard punch near the peak, hold, ease back.
  const peak = hasSlow ? a : clip.dur * 0.5;
  const z = clip.zoomScale ?? 1.15;
  const z0 = clip.zoomBase ?? 1.04;
  const scale = interpolate(
    t,
    [0, Math.max(0.01, peak - 0.35), peak, peak + sd + 0.2, clip.dur],
    [z0, z0 + (z - z0) * 0.25, z, z, z0 + (z - z0) * 0.4],
    { ...clamp, easing: Easing.inOut(Easing.cubic) }
  );
  const cx = (clip.zoomCx ?? 0.5) * 100;
  const cy = (clip.zoomCy ?? 0.5) * 100;
  const { width: W, height: H } = useVideoConfig();
  // Centered mode: translate the target toward frame center, clamped to avoid black edges.
  const lim = (v: number, m: number) => Math.max(-m, Math.min(m, v));
  const px = clip.center ? lim((0.5 - cx / 100) * W * scale, ((scale - 1) * W) / 2) : 0;
  const py = clip.center ? lim((0.5 - cy / 100) * H * scale, ((scale - 1) * H) / 2) : 0;

  // Impact shake + flash right at the peak.
  const since = clip.fx === false ? -1 : t - peak;
  const shakeAmt = since >= 0 && since < 0.25 ? (1 - since / 0.25) * 14 : 0;
  const sx = (random(`x${frame}`) - 0.5) * shakeAmt;
  const sy = (random(`y${frame}`) - 0.5) * shakeAmt;
  const flash = interpolate(since, [0, 0.03, 0.18], [0, 0.55, 0], clamp);
  const cutIn = interpolate(t, [0, 0.12], [0.6, 0], clamp);

  return (
    <AbsoluteFill style={{ background: C.black, overflow: "hidden" }}>
      <AbsoluteFill
        style={{
          transform: `translate(${sx + px}px, ${sy + py}px) scale(${scale})`,
          transformOrigin: clip.center ? "50% 50%" : `${cx}% ${cy}%`,
          filter: "contrast(1.12) saturate(1.15) brightness(1.02)",
        }}
      >
        {parts.map((p, i) => (
          <Sequence
            key={i}
            from={f(p.from)}
            durationInFrames={Math.max(1, f(p.len))}
          >
            <OffthreadVideo
              src={src}
              trimBefore={f(p.trim)}
              playbackRate={p.rate}
              volume={p.vol}
              style={{ width: "100%", height: "100%", objectFit: "cover" }}
            />
          </Sequence>
        ))}
      </AbsoluteFill>
      {/* Grade: purple shadows + vignette */}
      <AbsoluteFill
        style={{
          background: `linear-gradient(180deg, ${C.purple}22 0%, transparent 40%, ${C.purple}33 100%)`,
          mixBlendMode: "multiply",
        }}
      />
      <AbsoluteFill
        style={{
          background:
            "radial-gradient(ellipse at center, transparent 55%, rgba(0,0,0,0.55) 100%)",
        }}
      />
      {hasSlow && (
        <SlowBars
          active={t >= a && t < a + sd}
          localT={t - a}
          dur={sd}
        />
      )}
      <AbsoluteFill style={{ background: C.white, opacity: flash }} />
      <AbsoluteFill style={{ background: C.black, opacity: cutIn }} />
      {clip.label && <ActionTag text={clip.label} at={peak} />}
      {(clip.badge || clip.counterFrom !== undefined) && (
        <RallyChip
          badge={clip.badge}
          seconds={
            clip.counterFrom === undefined
              ? undefined
              : clip.counterFrom +
                (t < a
                  ? t * br
                  : t < a + sd
                  ? a * br + (t - a) * r
                  : a * br + sd * r + (t - a - sd) * br)
          }
        />
      )}
      {clip.setTag && <SetChip text={clip.setTag} />}
      {clip.caption && (
        <Caption
          text={clip.caption}
          at={clip.captionAt ?? 0}
          dur={clip.captionDur ?? clip.dur - (clip.captionAt ?? 0)}
        />
      )}
      {(clip.captions ?? []).map((c, i) => (
        <Caption key={`cap${i}`} text={c.text} at={c.at} dur={c.dur} />
      ))}
    </AbsoluteFill>
  );
};

// Subtitle for a spoken line: rises in, holds, fades out.
const Caption: React.FC<{ text: string; at: number; dur: number }> = ({ text, at, dur }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const local = frame - f(at);
  if (local < 0 || local > f(dur)) return null;
  const s = spring({ frame: local, fps, config: { damping: 14, stiffness: 200 } });
  const out = interpolate(local, [f(dur) - 6, f(dur)], [1, 0], clamp);
  return (
    <div
      style={{
        position: "absolute",
        left: 0,
        right: 0,
        bottom: 70,
        display: "flex",
        justifyContent: "center",
        opacity: Math.min(s, out),
        transform: `translateY(${interpolate(s, [0, 1], [30, 0])}px)`,
      }}
    >
      <div
        style={{
          maxWidth: 1500,
          fontFamily: body,
          fontWeight: 800,
          fontSize: 54,
          lineHeight: 1.2,
          textAlign: "center",
          color: C.white,
          background: "rgba(8,6,11,0.72)",
          borderLeft: `10px solid ${C.purpleHot}`,
          padding: "14px 30px",
          borderRadius: 8,
          whiteSpace: "pre-line",
        }}
      >
        {text}
      </div>
    </div>
  );
};

// Letterbox bars slide in during slow motion.
const SlowBars: React.FC<{ active: boolean; localT: number; dur: number }> = ({
  localT,
  dur,
}) => {
  const k = Math.min(
    interpolate(localT, [0, 0.2], [0, 1], clamp),
    interpolate(localT, [dur - 0.2, dur], [1, 0], clamp)
  );
  const h = 90 * k;
  return (
    <>
      <div style={{ position: "absolute", top: 0, left: 0, right: 0, height: h, background: C.black }} />
      <div style={{ position: "absolute", bottom: 0, left: 0, right: 0, height: h, background: C.black }} />
    </>
  );
};

const ActionTag: React.FC<{ text: string; at: number }> = ({ text, at }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const s = spring({ frame: frame - f(at), fps, config: { damping: 12, stiffness: 180 } });
  if (frame < f(at)) return null;
  return (
    <div
      style={{
        position: "absolute",
        left: 70,
        bottom: 120,
        transform: `translateX(${interpolate(s, [0, 1], [-60, 0])}px) skewX(-8deg)`,
        opacity: s,
        display: "flex",
        alignItems: "center",
      }}
    >
      <div style={{ width: 14, height: 92, background: C.purpleHot, marginRight: 16 }} />
      <div
        style={{
          fontFamily: display,
          fontSize: 92,
          color: C.white,
          letterSpacing: "0.02em",
          textShadow: `0 0 30px ${C.purple}, 0 4px 18px rgba(0,0,0,0.7)`,
        }}
      >
        {text}
      </div>
    </div>
  );
};

const RallyChip: React.FC<{ badge?: string; seconds?: number }> = ({ badge, seconds }) => (
  <div
    style={{
      position: "absolute",
      top: 60,
      left: 70,
      display: "flex",
      gap: 12,
      fontFamily: body,
      fontWeight: 800,
      fontSize: 34,
      color: C.white,
    }}
  >
    {badge && (
      <div style={{ background: C.purpleHot, padding: "8px 18px", borderRadius: 6 }}>▶▶ {badge}</div>
    )}
    {seconds !== undefined && (
      <div style={{ background: "rgba(8,6,11,0.7)", padding: "8px 18px", borderRadius: 6, fontVariantNumeric: "tabular-nums" }}>
        ⏱ {Math.floor(seconds)} s
      </div>
    )}
  </div>
);

const SetChip: React.FC<{ text: string }> = ({ text }) => {
  const frame = useCurrentFrame();
  const o = interpolate(frame, [0, 8], [0, 1], clamp);
  return (
    <div
      style={{
        position: "absolute",
        top: 60,
        right: 70,
        opacity: o,
        fontFamily: body,
        fontWeight: 800,
        fontSize: 30,
        letterSpacing: "0.18em",
        color: C.white,
        background: `${C.purple}CC`,
        padding: "10px 22px",
        borderRadius: 6,
      }}
    >
      {text}
    </div>
  );
};

// Full-screen typography cards.
const TitleView: React.FC<{ title: HypeTitle }> = ({ title }) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const out = interpolate(frame, [durationInFrames - 6, durationInFrames], [1, 0], clamp);

  if (title.kind === "score") {
    const s = spring({ frame, fps, config: { damping: 9, stiffness: 160 } });
    const shake = frame < 8 ? (random(`s${frame}`) - 0.5) * 24 : 0;
    return (
      <AbsoluteFill style={{ justifyContent: "center", alignItems: "center", opacity: out }}>
        <AbsoluteFill style={{ background: "rgba(8,6,11,0.55)" }} />
        <div
          style={{
            fontFamily: display,
            fontSize: 380,
            lineHeight: 1,
            color: C.white,
            transform: `translateX(${shake}px) scale(${interpolate(s, [0, 1], [2.4, 1])})`,
            textShadow: `0 0 60px ${C.purpleHot}, 0 0 140px ${C.purple}`,
          }}
        >
          {title.lines[0]}
        </div>
        {title.lines[1] && (
          <div
            style={{
              marginTop: 10,
              fontFamily: body,
              fontWeight: 800,
              fontSize: 76,
              letterSpacing: "0.12em",
              color: C.white,
              textShadow: `0 0 28px ${C.purple}, 0 4px 18px rgba(0,0,0,0.85)`,
              opacity: interpolate(frame, [6, 14], [0, 1], clamp),
            }}
          >
            {title.lines[1]}
          </div>
        )}
      </AbsoluteFill>
    );
  }

  if (title.kind === "stamp") {
    const s = spring({ frame, fps, config: { damping: 12, stiffness: 190 } });
    return (
      <AbsoluteFill style={{ opacity: out }}>
        <AbsoluteFill
          style={{
            background: "linear-gradient(180deg, rgba(8,6,11,0.75) 0%, rgba(8,6,11,0.25) 38%, transparent 55%)",
          }}
        />
        <div
          style={{
            position: "absolute",
            top: 90,
            left: 0,
            right: 0,
            textAlign: "center",
            fontFamily: display,
            fontSize: title.lines.length > 1 ? 104 : 124,
            lineHeight: 1.05,
            whiteSpace: "pre-line",
            color: C.white,
            opacity: s,
            transform: `scale(${interpolate(s, [0, 1], [1.4, 1])})`,
            textShadow: `0 0 36px ${C.purple}, 0 6px 24px rgba(0,0,0,0.85)`,
          }}
        >
          {title.lines.join("\n")}
        </div>
      </AbsoluteFill>
    );
  }

  // intro / outro: lines slam in one after another.
  const dark = 0.62;
  const gap = title.kind === "outro" ? 10 : 7;
  return (
    <AbsoluteFill style={{ justifyContent: "center", alignItems: "center", opacity: out }}>
      <AbsoluteFill style={{ background: `rgba(8,6,11,${dark})` }} />
      <AbsoluteFill
        style={{
          background: `radial-gradient(circle at 50% 50%, ${C.purple}55 0%, transparent 60%)`,
        }}
      />
      {title.lines.map((ln, i) => {
        const s = spring({ frame: frame - i * gap, fps, config: { damping: 11, stiffness: 200 } });
        const big = title.kind === "outro" || i === title.lines.length - 1;
        return (
          <div
            key={i}
            style={{
              fontFamily: display,
              fontSize: big ? 190 : 96,
              lineHeight: 1.02,
              color: big ? C.white : i % 2 ? C.purpleHot : C.white,
              opacity: s,
              transform: `scale(${interpolate(s, [0, 1], [1.6, 1])})`,
              textShadow: `0 0 40px ${C.purple}, 0 6px 24px rgba(0,0,0,0.8)`,
              textAlign: "center",
            }}
          >
            {ln}
          </div>
        );
      })}
    </AbsoluteFill>
  );
};

export const SM3Hype: React.FC<SM3HypeProps> = ({ clips, titles, music, ducks = [], musicVolume = 0.9 }) => {
  // Music gain at absolute video time t: ramps down (0.25 s) into each duck window.
  const gainAt = (t: number) => {
    let g = 1;
    for (const d of ducks) {
      const lvl = d.level ?? 0.25;
      const k = Math.min(
        interpolate(t, [d.start - 0.25, d.start], [0, 1], clamp),
        interpolate(t, [d.start + d.dur, d.start + d.dur + 0.4], [1, 0], clamp)
      );
      g = Math.min(g, 1 - (1 - lvl) * k);
    }
    return g * musicVolume;
  };
  return (
    <AbsoluteFill style={{ background: C.black }}>
      {clips.map((c, i) => (
        <Sequence key={`c${i}`} from={f(c.start)} durationInFrames={Math.max(1, f(c.dur))}>
          <ClipView clip={c} />
        </Sequence>
      ))}
      {titles.map((tt, i) => (
        <Sequence key={`t${i}`} from={f(tt.start)} durationInFrames={Math.max(1, f(tt.dur))}>
          <TitleView title={tt} />
        </Sequence>
      ))}
      {music.map((m, i) => (
        <Sequence key={`m${i}`} from={f(m.at)} durationInFrames={Math.max(1, f(m.to - m.from))}>
          <Audio
            src={resolveAsset(m.src)}
            trimBefore={f(m.from)}
            volume={(fr) => gainAt(m.at + fr / FPS)}
          />
        </Sequence>
      ))}
    </AbsoluteFill>
  );
};

export const calculateSM3HypeMetadata: CalculateMetadataFunction<SM3HypeProps> = async ({
  props,
}) => ({
  durationInFrames: Math.max(1, f(props.totalSeconds)),
  fps: FPS,
  width: 1920,
  height: 1080,
});
