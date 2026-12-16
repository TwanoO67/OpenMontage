import {
  AbsoluteFill,
  interpolate,
  spring,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { T, PANEL } from "./theme";

// S1 — Charge réelle vs charge mentale.
// Each element is revealed (slowly) only when the voice mentions it, via the
// `steps` prop (local seconds from the schema's Sequence start).
export const ChargeBalance: React.FC<{
  fontFamily: string;
  steps?: { real: number; mental: number; punch: number };
}> = ({ fontFamily, steps = { real: 1.6, mental: 4.1, punch: 7.8 } }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  // slow reveal: ~0.8s spring
  const rev = (at: number) =>
    spring({ frame: frame - at * fps, fps, config: { damping: 22, stiffness: 60 } });

  const enter = rev(0);
  const realR = rev(steps.real);
  const mentalR = rev(steps.mental);
  const punch = rev(steps.punch);

  // mental bar grows slowly over ~3s after it is mentioned
  const grow = interpolate(
    frame,
    [steps.mental * fps, (steps.mental + 3) * fps],
    [0.3, 1],
    { extrapolateLeft: "clamp", extrapolateRight: "clamp" }
  );
  const realH = 240;
  const mentalH = 120 + grow * 430;

  const Col: React.FC<{
    label: string;
    sub: string;
    icon: string;
    height: number;
    color: string;
    reveal: number;
    overflow?: boolean;
  }> = ({ label, sub, icon, height, color, reveal, overflow }) => (
    <div
      style={{
        flex: 1,
        display: "flex",
        flexDirection: "column",
        alignItems: "center",
        justifyContent: "flex-end",
        height: 640,
        opacity: reveal,
        transform: `translateY(${interpolate(reveal, [0, 1], [30, 0])}px)`,
      }}
    >
      <div style={{ fontSize: 64, marginBottom: 10 }}>{icon}</div>
      <div
        style={{
          width: 220,
          height,
          borderRadius: 22,
          background: `linear-gradient(180deg, ${color} 0%, ${color}cc 100%)`,
          boxShadow: `0 0 38px ${color}66`,
          border: overflow ? `3px dashed ${T.text}` : "none",
          display: "flex",
          alignItems: "flex-start",
          justifyContent: "center",
          paddingTop: 14,
        }}
      >
        {overflow && grow > 0.85 && (
          <span style={{ fontSize: 30, opacity: 0.9 }}>▲▲▲</span>
        )}
      </div>
      <div
        style={{
          fontFamily,
          fontWeight: 800,
          fontSize: 34,
          color: T.text,
          marginTop: 18,
          letterSpacing: "-0.01em",
        }}
      >
        {label}
      </div>
      <div style={{ fontFamily, fontSize: 23, color: T.muted, marginTop: 4 }}>
        {sub}
      </div>
    </div>
  );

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
          padding: "30px 30px 26px",
          display: "flex",
          flexDirection: "column",
          backdropFilter: "blur(4px)",
        }}
      >
        <div
          style={{
            fontFamily,
            fontWeight: 800,
            fontSize: 40,
            color: T.text,
            textAlign: "center",
            marginBottom: 8,
          }}
        >
          Charge réelle <span style={{ color: T.muted }}>vs</span> charge mentale
        </div>
        <div style={{ display: "flex", flex: 1, gap: 24 }}>
          <Col
            label="CHARGE RÉELLE"
            sub="le travail concret"
            icon="📋"
            height={realH}
            color={T.cyan}
            reveal={realR}
          />
          <Col
            label="CHARGE MENTALE"
            sub="les pensées qui tournent"
            icon="🧠"
            height={mentalH}
            color={T.pink}
            reveal={mentalR}
            overflow
          />
        </div>
        <div
          style={{
            opacity: punch,
            transform: `scale(${interpolate(punch, [0, 1], [0.9, 1])})`,
            textAlign: "center",
            fontFamily,
            fontWeight: 800,
            fontSize: 30,
            color: T.bg,
            background: `linear-gradient(90deg, ${T.violet}, ${T.pink})`,
            borderRadius: 18,
            padding: "14px 18px",
            marginTop: 14,
          }}
        >
          Le lâcher-prise agit sur la charge MENTALE
        </div>
      </div>
    </AbsoluteFill>
  );
};
