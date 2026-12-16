import {
  AbsoluteFill,
  interpolate,
  spring,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { T, PANEL } from "./theme";

// S4 — La méthode. Each question is checked when the voice asks it; the
// alternative-thought swap lands when he gives the example. Driven by `steps`
// (local seconds from Sequence start): { q: [t1, t2, t3], swap }.
const QUESTIONS = [
  "Cette pensée est-elle nécessaire ?",
  "M'aide-t-elle à atteindre mon objectif ?",
  "Est-elle centrée sur mes valeurs ?",
];

export const MethodSteps: React.FC<{
  fontFamily: string;
  steps?: { q: number[]; swap: number };
}> = ({ fontFamily, steps = { q: [1.0, 3.5, 12.2], swap: 21.4 } }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const rev = (at: number) =>
    spring({ frame: frame - at * fps, fps, config: { damping: 22, stiffness: 60 } });
  const enter = rev(0);
  const swap = rev(steps.swap);

  const Row: React.FC<{ i: number; text: string }> = ({ i, text }) => {
    const reveal = rev(steps.q[i]);
    const checked = reveal > 0.5;
    return (
      <div
        style={{
          display: "flex",
          alignItems: "center",
          gap: 16,
          background: T.surface2,
          borderRadius: 16,
          padding: "16px 18px",
          marginBottom: 14,
          border: `1px solid ${T.line}`,
          opacity: reveal,
          transform: `translateX(${interpolate(reveal, [0, 1], [-24, 0])}px)`,
        }}
      >
        <div
          style={{
            width: 46,
            height: 46,
            borderRadius: 12,
            flexShrink: 0,
            background: checked ? T.green : "transparent",
            border: `2px solid ${checked ? T.green : T.muted}`,
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            color: T.bg,
            fontWeight: 900,
            fontSize: 30,
          }}
        >
          {checked ? "✓" : ""}
        </div>
        <div
          style={{
            fontFamily,
            fontWeight: 700,
            fontSize: 28,
            color: T.text,
            lineHeight: 1.1,
          }}
        >
          <span style={{ color: T.violetSoft, fontWeight: 900 }}>{i + 1}.</span>{" "}
          {text}
        </div>
      </div>
    );
  };

  return (
    <AbsoluteFill style={{ pointerEvents: "none" }}>
      <div
        style={{
          position: "absolute",
          left: PANEL.left,
          right: PANEL.right,
          top: PANEL.top,
          bottom: PANEL.bottom,
          opacity: enter,
          transform: `translateY(${interpolate(enter, [0, 1], [40, 0])}px)`,
          background: `${T.surface}E6`,
          border: `1px solid ${T.line}`,
          borderRadius: 34,
          padding: "26px 26px",
          display: "flex",
          flexDirection: "column",
        }}
      >
        <div
          style={{
            fontFamily,
            fontWeight: 800,
            fontSize: 38,
            color: T.text,
            textAlign: "center",
            marginBottom: 18,
          }}
        >
          ✅ La méthode — 3 questions
        </div>

        {QUESTIONS.map((q, i) => (
          <Row key={i} i={i} text={q} />
        ))}

        <div
          style={{
            opacity: swap,
            transform: `translateY(${interpolate(swap, [0, 1], [24, 0])}px)`,
            marginTop: 10,
            display: "flex",
            alignItems: "center",
            gap: 14,
          }}
        >
          <div
            style={{
              flex: 1,
              background: "transparent",
              border: `2px solid ${T.red}`,
              borderRadius: 14,
              padding: "12px 14px",
              color: T.muted,
              fontFamily,
              fontSize: 22,
              textDecoration: "line-through",
            }}
          >
            « Je n'y arriverai jamais »
          </div>
          <div style={{ fontSize: 34, color: T.cyan }}>➜</div>
          <div
            style={{
              flex: 1.2,
              background: `linear-gradient(90deg, ${T.violet}, ${T.pink})`,
              borderRadius: 14,
              padding: "12px 14px",
              color: T.text,
              fontFamily,
              fontWeight: 700,
              fontSize: 22,
            }}
          >
            « Ce qui compte, c'est de donner le meilleur de moi-même »
          </div>
        </div>
      </div>
    </AbsoluteFill>
  );
};
