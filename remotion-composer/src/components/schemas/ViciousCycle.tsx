import {
  AbsoluteFill,
  interpolate,
  spring,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { T, PANEL } from "./theme";

// S2 — Le cercle vicieux. Each node + the loop-back arrow is revealed only
// when the voice reaches it, via `steps` (local seconds from Sequence start):
// steps = [node1, node2, node3, node4, loopBack].
const NODES = [
  { icon: "💭", title: "Pensée automatique", sub: "« ça sert à rien »", color: T.violetSoft },
  { icon: "😞", title: "Émotion", sub: "frustration / stress", color: T.pink },
  { icon: "📉", title: "Démotivation", sub: "on fait le minimum", color: T.amber },
  { icon: "❌", title: "Retours négatifs", sub: "", color: T.red },
];

export const ViciousCycle: React.FC<{
  fontFamily: string;
  steps?: number[];
}> = ({ fontFamily, steps = [1.25, 21.5, 27.5, 32.9, 35.1] }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const rev = (at: number) =>
    spring({ frame: frame - at * fps, fps, config: { damping: 22, stiffness: 60 } });
  const enter = rev(0);

  const pos = [
    { top: "13%", left: "50%" },
    { top: "50%", left: "82%" },
    { top: "87%", left: "50%" },
    { top: "50%", left: "18%" },
  ];

  const Node: React.FC<{ i: number }> = ({ i }) => {
    const n = NODES[i];
    const appear = rev(steps[i]);
    return (
      <div
        style={{
          position: "absolute",
          top: pos[i].top,
          left: pos[i].left,
          transform: `translate(-50%, -50%) scale(${interpolate(
            appear,
            [0, 1],
            [0.6, 1]
          )})`,
          opacity: appear,
          width: 250,
          background: T.surface2,
          border: `2px solid ${n.color}`,
          boxShadow: `0 0 26px ${n.color}55`,
          borderRadius: 20,
          padding: "12px 14px",
          textAlign: "center",
        }}
      >
        <div style={{ fontSize: 40 }}>{n.icon}</div>
        <div
          style={{
            fontFamily,
            fontWeight: 800,
            fontSize: 26,
            color: T.text,
            lineHeight: 1.05,
          }}
        >
          {n.title}
        </div>
        {n.sub ? (
          <div style={{ fontFamily, fontSize: 20, color: T.muted }}>{n.sub}</div>
        ) : null}
      </div>
    );
  };

  const loopBack = rev(steps[4]);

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
          padding: "26px 24px",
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
            marginBottom: 6,
          }}
        >
          🔄 Le cercle vicieux
        </div>
        <div style={{ position: "relative", flex: 1 }}>
          <svg
            viewBox="0 0 100 100"
            preserveAspectRatio="none"
            style={{ position: "absolute", inset: 0, width: "100%", height: "100%" }}
          >
            <circle
              cx="50"
              cy="50"
              r="32"
              fill="none"
              stroke={T.line}
              strokeWidth="0.6"
              strokeDasharray="2 2"
            />
            {[[50, 18], [82, 50], [50, 82], [18, 50]].map((p, i) => (
              <circle
                key={i}
                cx={p[0]}
                cy={p[1]}
                r="1.4"
                fill={T.cyan}
                opacity={frame > steps[i] * fps ? 0.9 : 0.12}
              />
            ))}
          </svg>
          {NODES.map((_, i) => (
            <Node key={i} i={i} />
          ))}
        </div>
        <div
          style={{
            opacity: loopBack,
            textAlign: "center",
            fontFamily,
            fontSize: 24,
            color: T.amber,
            marginTop: 8,
          }}
        >
          ↩ …ce qui « prouve » que la pensée était vraie
        </div>
      </div>
    </AbsoluteFill>
  );
};
