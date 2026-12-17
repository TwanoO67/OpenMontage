// Vertical (9:16) hype short for SM3 Sélestat volley: a video panel between a live
// scoreboard (top) and kinetic typography (bottom), beat-synced pulses, whip cuts and
// comic "hit-stop" freezes on the key impacts.
import {
  AbsoluteFill,
  Audio,
  CalculateMetadataFunction,
  Easing,
  Freeze,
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

const { fontFamily: display } = loadFont("normal", { weights: ["400"], subsets: ["latin"] });
const { fontFamily: body } = loadInter("normal", { weights: ["600", "800"], subsets: ["latin"] });

const C = { black: "#08060B", purple: "#7B2CBF", hot: "#B05CFF", white: "#F7F3FF", grey: "#5A5462" };
const FPS = 30;
const W = 1080;
const H = 1920;
const PANEL_TOP = 430;
const PANEL_H = 1060;
const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;
const f = (s: number) => Math.round(s * FPS);

export interface ShortClip {
  src: string;
  start: number; // video time (s)
  dur: number; // on-screen duration (s), freeze included
  from: number; // source offset (s)
  pan?: [number, number][]; // [clip-local time, horizontal center 0-1]
  cy?: number;
  contain?: boolean; // show the whole 16:9 frame over a blurred copy
  freezeAt?: number; // clip-local time of the impact
  freezeDur?: number;
  fcx?: number; // freeze zoom target
  fcy?: number;
  gray?: boolean; // lost-set look: desaturated, glitchy
  vol?: number;
  dir?: 1 | -1; // whip direction
  badge?: string;
}

export interface ShortText {
  start: number;
  dur: number;
  big: string;
  small?: string;
  tone?: "hot" | "white" | "grey";
}

export interface HudState {
  at: number;
  us: number;
  them: number;
  pips: ("w" | "l" | "o" | "n")[]; // won, lost, ongoing, not played
  label: string;
}

export type SM3ShortProps = {
  clips: ShortClip[];
  texts: ShortText[];
  hud: HudState[];
  hudFrom: number;
  intro: { start: number; dur: number; kicker: string; lines: string[] };
  end: { start: number; lines: string[]; small: string[] };
  music: { src: string; at: number; from: number; to: number }[];
  beat: number; // seconds per beat
  dropAt: number; // video time where the pulses start
  totalSeconds: number;
  fadeOut?: number;
};

function asset(src: string) {
  return /^(https?:|data:)/.test(src) ? src : staticFile(src);
}

const lerpPan = (pan: [number, number][] | undefined, t: number) => {
  if (!pan || pan.length === 0) return 0.5;
  if (pan.length === 1) return pan[0][1];
  return interpolate(t, pan.map((p) => p[0]), pan.map((p) => p[1]), {
    ...clamp,
    easing: Easing.inOut(Easing.sin),
  });
};

// Video layers of one clip: normal → frozen impact → normal.
const Footage: React.FC<{ clip: ShortClip; style?: React.CSSProperties; muted?: boolean }> = ({
  clip,
  style,
  muted,
}) => {
  const src = asset(clip.src);
  const vol = muted ? 0 : clip.vol ?? 0.35;
  const vs: React.CSSProperties = { width: "100%", height: "100%", objectFit: "cover", ...style };
  if (clip.freezeAt === undefined) {
    return (
      <AbsoluteFill>
        <OffthreadVideo src={src} trimBefore={f(clip.from)} volume={vol} style={vs} />
      </AbsoluteFill>
    );
  }
  const a = clip.freezeAt;
  const fd = clip.freezeDur ?? 0.35;
  return (
    <AbsoluteFill>
      <Sequence durationInFrames={f(a)}>
        <OffthreadVideo src={src} trimBefore={f(clip.from)} volume={vol} style={vs} />
      </Sequence>
      <Sequence from={f(a)} durationInFrames={f(fd)}>
        <Freeze frame={0}>
          <OffthreadVideo src={src} trimBefore={f(clip.from + a)} muted style={vs} />
        </Freeze>
      </Sequence>
      <Sequence from={f(a + fd)}>
        <OffthreadVideo src={src} trimBefore={f(clip.from + a)} volume={vol} style={vs} />
      </Sequence>
    </AbsoluteFill>
  );
};

const Panel: React.FC<{ clip: ShortClip; beat: number; dropAt: number }> = ({ clip, beat, dropAt }) => {
  const frame = useCurrentFrame();
  const t = frame / FPS;
  const absT = clip.start + t;

  // Beat pulse after the drop.
  const sinceBeat = absT >= dropAt ? (absT - dropAt) % beat : 99;
  const pulse = absT >= dropAt ? Math.exp(-sinceBeat * 9) : 0;

  // Whip-in on the cut.
  const dir = clip.dir ?? 1;
  const whip = interpolate(t, [0, 0.18], [1, 0], { ...clamp, easing: Easing.out(Easing.cubic) });

  // Freeze punch.
  const fa = clip.freezeAt ?? -10;
  const fd = clip.freezeDur ?? 0.35;
  const inFreeze = t >= fa && t < fa + fd;
  const fk = inFreeze ? spring({ frame: frame - f(fa), fps: FPS, config: { damping: 12, stiffness: 260 } }) : 0;
  const afterFlash = interpolate(t - fa, [0, 0.05, 0.25], [0, 0.85, 0], clamp);
  const shake = inFreeze ? (1 - (t - fa) / fd) * 22 : 0;
  const sx = (random(`sx${frame}`) - 0.5) * shake;
  const sy = (random(`sy${frame}`) - 0.5) * shake;

  // Cover geometry: video height = panel height, width = 16:9 of it.
  const vw = (PANEL_H * 16) / 9;
  const cx = lerpPan(clip.pan, t);
  const off = Math.max(-(vw - W), Math.min(0, W / 2 - cx * vw));
  const z = 1 + 0.035 * pulse + 0.35 * fk;
  const ocx = clip.fcx ?? cx;
  const ocy = clip.fcy ?? 0.4;

  // Lost-set glitch.
  const g = clip.gray ? random(`g${Math.floor(frame / 2)}`) : 0;
  const gx = clip.gray ? (g - 0.5) * 30 * (g > 0.7 ? 1 : 0.2) : 0;

  const grade = clip.gray
    ? "grayscale(1) contrast(1.35) brightness(0.85)"
    : inFreeze
    ? "grayscale(1) contrast(1.7) brightness(1.05)"
    : "contrast(1.12) saturate(1.2) brightness(1.03)";

  const inner = clip.contain ? (
    <AbsoluteFill>
      <AbsoluteFill style={{ filter: "blur(28px) brightness(0.45)", transform: "scale(1.15)" }}>
        <Footage clip={clip} muted />
      </AbsoluteFill>
      <div
        style={{
          position: "absolute",
          left: 0,
          width: W,
          top: (PANEL_H - (W * 9) / 16) / 2,
          height: (W * 9) / 16,
          boxShadow: "0 20px 60px rgba(0,0,0,0.7)",
        }}
      >
        <Footage clip={clip} />
      </div>
    </AbsoluteFill>
  ) : (
    <div style={{ position: "absolute", top: 0, left: off, width: vw, height: PANEL_H }}>
      <Footage clip={clip} />
    </div>
  );

  return (
    <div
      style={{
        position: "absolute",
        top: PANEL_TOP,
        left: 0,
        width: W,
        height: PANEL_H,
        overflow: "hidden",
        transform: `translateX(${dir * whip * 260 + gx}px)`,
        filter: whip > 0.05 ? `blur(${whip * 18}px)` : undefined,
      }}
    >
      <AbsoluteFill
        style={{
          transform: `translate(${sx}px, ${sy}px) scale(${z})`,
          transformOrigin: `${(clip.contain ? 0.5 : (ocx * vw + off) / W) * 100}% ${ocy * 100}%`,
          filter: grade,
        }}
      >
        {inner}
      </AbsoluteFill>
      {/* Purple duotone during the freeze, club tint otherwise */}
      <AbsoluteFill
        style={{
          background: inFreeze ? C.purple : `linear-gradient(180deg, ${C.purple}30, transparent 35%, transparent 70%, ${C.purple}40)`,
          mixBlendMode: inFreeze ? "color" : "multiply",
          opacity: inFreeze ? 0.85 : 1,
        }}
      />
      {inFreeze && <SpeedLines t={t - fa} />}
      {clip.gray && <Scanlines frame={frame} />}
      <AbsoluteFill style={{ background: "radial-gradient(ellipse at center, transparent 60%, rgba(0,0,0,0.55) 100%)" }} />
      <AbsoluteFill style={{ background: C.white, opacity: Math.max(afterFlash, whip * 0.5) }} />
      {clip.badge && (
        <div
          style={{
            position: "absolute",
            top: 28,
            left: 28,
            fontFamily: body,
            fontWeight: 800,
            fontSize: 38,
            color: C.white,
            background: C.grey,
            padding: "6px 18px",
            borderRadius: 6,
          }}
        >
          ▶▶ {clip.badge}
        </div>
      )}
    </div>
  );
};

const SpeedLines: React.FC<{ t: number }> = ({ t }) => {
  const o = interpolate(t, [0, 0.06], [0, 0.9], clamp);
  const lines = Array.from({ length: 36 }, (_, i) => {
    const a = (i / 36) * Math.PI * 2 + random(`a${i}`) * 0.15;
    const len = 300 + random(`l${i}`) * 400;
    return { a, len, w: 3 + random(`w${i}`) * 7 };
  });
  return (
    <svg width={W} height={PANEL_H} style={{ position: "absolute", inset: 0, opacity: o }}>
      {lines.map((l, i) => {
        const r0 = 420 + 140 * t;
        const x1 = W / 2 + Math.cos(l.a) * r0;
        const y1 = PANEL_H / 2 + Math.sin(l.a) * r0;
        const x2 = W / 2 + Math.cos(l.a) * (r0 + l.len);
        const y2 = PANEL_H / 2 + Math.sin(l.a) * (r0 + l.len);
        return <line key={i} x1={x1} y1={y1} x2={x2} y2={y2} stroke={C.white} strokeWidth={l.w} strokeLinecap="round" />;
      })}
    </svg>
  );
};

const Scanlines: React.FC<{ frame: number }> = ({ frame }) => (
  <AbsoluteFill
    style={{
      backgroundImage: "repeating-linear-gradient(0deg, rgba(0,0,0,0.25) 0px, rgba(0,0,0,0.25) 2px, transparent 2px, transparent 6px)",
      transform: `translateY(${(frame * 3) % 6}px)`,
    }}
  />
);

// Giant outlined marquee behind the bands.
const Marquee: React.FC<{ y: number; speed: number; text: string }> = ({ y, speed, text }) => {
  const frame = useCurrentFrame();
  const x = -((frame * speed) % 1400);
  return (
    <div
      style={{
        position: "absolute",
        top: y,
        left: x,
        whiteSpace: "nowrap",
        fontFamily: display,
        fontSize: 300,
        lineHeight: 1,
        color: "transparent",
        WebkitTextStroke: `3px ${C.purple}`,
        opacity: 0.35,
      }}
    >
      {Array(6).fill(text).join("  ")}
    </div>
  );
};

const Hud: React.FC<{ states: HudState[]; from: number; beat: number; dropAt: number }> = ({
  states,
  from,
  beat,
  dropAt,
}) => {
  const frame = useCurrentFrame();
  const t = frame / FPS;
  if (t < from) return null;
  let i = 0;
  states.forEach((s, k) => {
    if (t >= s.at) i = k;
  });
  const st = states[i];
  const sinceChange = t - st.at;
  const enter = spring({ frame: frame - f(from), fps: FPS, config: { damping: 13, stiffness: 180 } });
  const bump = i > 0 ? Math.exp(-sinceChange * 6) : 0;
  const sinceBeat = t >= dropAt ? (t - dropAt) % beat : 99;
  const glow = t >= dropAt ? Math.exp(-sinceBeat * 7) : 0;
  const num = (v: number, hot: boolean) => (
    <div
      style={{
        fontFamily: display,
        fontSize: 170,
        lineHeight: 1,
        width: 120,
        textAlign: "center",
        color: hot ? C.white : "#CFC6DA",
        textShadow: `0 0 ${30 + 50 * glow}px ${C.hot}`,
        transform: `scale(${1 + 0.5 * bump})`,
      }}
    >
      {v}
    </div>
  );
  const team = (name: string, align: "left" | "right") => (
    <div style={{ fontFamily: display, fontSize: 64, color: C.white, width: 330, textAlign: align, letterSpacing: "0.02em" }}>
      {name}
    </div>
  );
  return (
    <div
      style={{
        position: "absolute",
        top: 70,
        left: 0,
        width: W,
        opacity: enter,
        transform: `translateY(${interpolate(enter, [0, 1], [-120, 0])}px)`,
      }}
    >
      <div style={{ display: "flex", justifyContent: "center", alignItems: "center", gap: 10 }}>
        {team("SÉLESTAT", "right")}
        {num(st.us, true)}
        <div style={{ fontFamily: display, fontSize: 110, color: C.hot }}>–</div>
        {num(st.them, false)}
        {team("HAGUENAU", "left")}
      </div>
      <div style={{ display: "flex", justifyContent: "center", alignItems: "center", gap: 18, marginTop: 18 }}>
        {st.pips.map((p, k) => (
          <div
            key={k}
            style={{
              width: 64,
              height: 14,
              borderRadius: 7,
              background: p === "w" ? C.hot : p === "l" ? C.grey : p === "o" ? C.white : "rgba(255,255,255,0.15)",
              boxShadow: p === "w" ? `0 0 18px ${C.hot}` : undefined,
              opacity: p === "o" ? 0.55 + 0.45 * glow : 1,
            }}
          />
        ))}
        <div
          style={{
            marginLeft: 14,
            fontFamily: body,
            fontWeight: 800,
            fontSize: 36,
            letterSpacing: "0.18em",
            color: C.white,
          }}
        >
          {st.label}
        </div>
      </div>
    </div>
  );
};

// Bottom kinetic word: slams in with a chromatic split.
const Kinetic: React.FC<{ text: ShortText }> = ({ text }) => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const s = spring({ frame, fps: FPS, config: { damping: 10, stiffness: 220 } });
  const out = interpolate(frame, [durationInFrames - 5, durationInFrames], [1, 0], clamp);
  const split = interpolate(frame, [0, 10], [26, 0], clamp);
  const col = text.tone === "grey" ? "#BDB5C8" : text.tone === "white" ? C.white : C.white;
  const size = text.big.length > 12 ? 118 : text.big.length > 7 ? 150 : 210;
  const layer = (color: string, dx: number, blend?: boolean): React.CSSProperties => ({
    position: "absolute",
    left: 0,
    right: 0,
    textAlign: "center",
    fontFamily: display,
    fontSize: size,
    lineHeight: 1,
    color,
    transform: `translateX(${dx}px)`,
    mixBlendMode: blend ? "screen" : undefined,
    whiteSpace: "nowrap",
  });
  return (
    <AbsoluteFill style={{ opacity: out }}>
      <div
        style={{
          position: "absolute",
          top: PANEL_TOP + PANEL_H + (H - PANEL_TOP - PANEL_H - size - (text.small ? 70 : 0)) / 2,
          left: 0,
          width: W,
          height: size,
          transform: `scale(${interpolate(s, [0, 1], [1.9, 1])}) skewX(-6deg)`,
          opacity: s,
        }}
      >
        <div style={layer("#FF2E88", -split, true)}>{text.big}</div>
        <div style={layer("#2EE6FF", split, true)}>{text.big}</div>
        <div
          style={{
            ...layer(col, 0),
            textShadow: text.tone === "grey" ? undefined : `0 0 40px ${C.purple}, 0 6px 20px rgba(0,0,0,0.8)`,
          }}
        >
          {text.big}
        </div>
      </div>
      {text.small && (
        <div
          style={{
            position: "absolute",
            top: PANEL_TOP + PANEL_H + (H - PANEL_TOP - PANEL_H - size - 70) / 2 + size + 20,
            left: 0,
            width: W,
            textAlign: "center",
            fontFamily: body,
            fontWeight: 800,
            fontSize: 46,
            letterSpacing: "0.14em",
            color: text.tone === "grey" ? "#BDB5C8" : C.hot,
            opacity: interpolate(frame, [5, 12], [0, 1], clamp),
            transform: `translateY(${interpolate(frame, [5, 12], [20, 0], clamp)}px)`,
          }}
        >
          {text.small}
        </div>
      )}
    </AbsoluteFill>
  );
};

const Intro: React.FC<{ kicker: string; lines: string[]; beat: number }> = ({ kicker, lines, beat }) => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const out = interpolate(frame, [durationInFrames - 6, durationInFrames], [1, 0], clamp);
  return (
    <AbsoluteFill style={{ opacity: out }}>
      <div
        style={{
          position: "absolute",
          top: 150,
          width: W,
          textAlign: "center",
          fontFamily: body,
          fontWeight: 800,
          fontSize: 42,
          letterSpacing: "0.22em",
          color: C.hot,
          opacity: interpolate(frame, [0, 10], [0, 1], clamp),
        }}
      >
        {kicker}
      </div>
      {lines.map((ln, i) => {
        const s = spring({ frame: frame - f(beat * (i + 1)), fps: FPS, config: { damping: 11, stiffness: 220 } });
        return (
          <div
            key={i}
            style={{
              position: "absolute",
              top: i === 0 ? PANEL_TOP + PANEL_H + 40 : PANEL_TOP + PANEL_H + 230,
              width: W,
              textAlign: "center",
              fontFamily: display,
              fontSize: i === 0 ? 190 : 110,
              lineHeight: 1,
              color: i === 0 ? C.white : C.hot,
              opacity: s,
              transform: `scale(${interpolate(s, [0, 1], [1.8, 1])})`,
              textShadow: `0 0 40px ${C.purple}`,
            }}
          >
            {ln}
          </div>
        );
      })}
    </AbsoluteFill>
  );
};

const EndCard: React.FC<{ lines: string[]; small: string[]; beat: number }> = ({ lines, small, beat }) => {
  const frame = useCurrentFrame();
  const bg = interpolate(frame, [0, 10], [0, 0.78], clamp);
  return (
    <AbsoluteFill>
      <AbsoluteFill style={{ background: `rgba(8,6,11,${bg})` }} />
      <AbsoluteFill style={{ background: `radial-gradient(circle at 50% 45%, ${C.purple}66 0%, transparent 60%)`, opacity: bg }} />
      <AbsoluteFill style={{ justifyContent: "center", alignItems: "center", flexDirection: "column" }}>
        {lines.map((ln, i) => {
          const s = spring({ frame: frame - f(i * beat), fps: FPS, config: { damping: 11, stiffness: 200 } });
          return (
            <div
              key={i}
              style={{
                fontFamily: display,
                fontSize: i === 0 ? 120 : 150,
                lineHeight: 1.05,
                color: i === 0 ? C.hot : C.white,
                opacity: s,
                transform: `scale(${interpolate(s, [0, 1], [1.7, 1])})`,
                textShadow: `0 0 40px ${C.purple}`,
                textAlign: "center",
              }}
            >
              {ln}
            </div>
          );
        })}
        {small.map((ln, i) => (
          <div
            key={`s${i}`}
            style={{
              marginTop: i === 0 ? 40 : 6,
              fontFamily: body,
              fontWeight: 800,
              fontSize: 50,
              letterSpacing: "0.16em",
              color: C.white,
              opacity: interpolate(frame, [f((lines.length + i) * beat), f((lines.length + i) * beat) + 8], [0, 1], clamp),
            }}
          >
            {ln}
          </div>
        ))}
      </AbsoluteFill>
    </AbsoluteFill>
  );
};

export const SM3Short: React.FC<SM3ShortProps> = (p) => {
  const frame = useCurrentFrame();
  const t = frame / FPS;
  const fade = p.fadeOut ?? 1.5;
  const black = interpolate(t, [p.totalSeconds - fade, p.totalSeconds], [0, 1], clamp);
  const sinceBeat = t >= p.dropAt ? (t - p.dropAt) % p.beat : 99;
  const glow = t >= p.dropAt ? Math.exp(-sinceBeat * 6) : 0;
  return (
    <AbsoluteFill style={{ background: C.black }}>
      <AbsoluteFill
        style={{
          background: `radial-gradient(ellipse at 50% 15%, ${C.purple}${Math.round(40 + 60 * glow)
            .toString(16)
            .padStart(2, "0")} 0%, transparent 55%), radial-gradient(ellipse at 50% 95%, ${C.purple}55 0%, transparent 50%)`,
        }}
      />
      <Marquee y={20} speed={4} text="SÉLESTAT" />
      <Marquee y={PANEL_TOP + PANEL_H + 60} speed={-3} text="SM3 · ALLEZ" />
      {p.clips.map((c, i) => (
        <Sequence key={`c${i}`} from={f(c.start)} durationInFrames={Math.max(1, f(c.dur))}>
          <Panel clip={c} beat={p.beat} dropAt={p.dropAt} />
        </Sequence>
      ))}
      {/* Panel frame lines */}
      <div style={{ position: "absolute", top: PANEL_TOP - 6, left: 0, width: W, height: 6, background: C.hot, boxShadow: `0 0 ${20 + 40 * glow}px ${C.hot}` }} />
      <div style={{ position: "absolute", top: PANEL_TOP + PANEL_H, left: 0, width: W, height: 6, background: C.hot, boxShadow: `0 0 ${20 + 40 * glow}px ${C.hot}` }} />
      <Hud states={p.hud} from={p.hudFrom} beat={p.beat} dropAt={p.dropAt} />
      <Sequence from={f(p.intro.start)} durationInFrames={f(p.intro.dur)}>
        <Intro kicker={p.intro.kicker} lines={p.intro.lines} beat={p.beat} />
      </Sequence>
      {p.texts.map((tx, i) => (
        <Sequence key={`t${i}`} from={f(tx.start)} durationInFrames={Math.max(1, f(tx.dur))}>
          <Kinetic text={tx} />
        </Sequence>
      ))}
      <Sequence from={f(p.end.start)}>
        <EndCard lines={p.end.lines} small={p.end.small} beat={p.beat} />
      </Sequence>
      {p.music.map((m, i) => (
        <Sequence key={`m${i}`} from={f(m.at)} durationInFrames={Math.max(1, f(m.to - m.from))}>
          <Audio src={asset(m.src)} trimBefore={f(m.from)} volume={0.9} />
        </Sequence>
      ))}
      <AbsoluteFill style={{ background: "#000", opacity: black }} />
    </AbsoluteFill>
  );
};

export const calculateSM3ShortMetadata: CalculateMetadataFunction<SM3ShortProps> = async ({ props }) => ({
  durationInFrames: Math.max(1, f(props.totalSeconds)),
  fps: FPS,
  width: W,
  height: H,
});
