import {
  AbsoluteFill,
  interpolate,
  spring,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { T, PANEL } from "./theme";

// S3 — Le filtre / l'agent de douane. Revealed in sync with the voice via
// `steps` (local seconds from Sequence start):
// { arrive, gate, douane, outputs }.
export const ThoughtFilter: React.FC<{
  fontFamily: string;
  steps?: { arrive: number; gate: number; douane: number; outputs: number };
}> = ({
  fontFamily,
  steps = { arrive: 1.2, gate: 7.3, douane: 13.0, outputs: 16.5 },
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const rev = (at: number) =>
    spring({ frame: frame - at * fps, fps, config: { damping: 22, stiffness: 60 } });
  const enter = rev(0);

  // thought travels from "arrive" to "gate" (slowly)
  const travel = interpolate(
    frame,
    [steps.arrive * fps, steps.gate * fps],
    [0, 1],
    { extrapolateLeft: "clamp", extrapolateRight: "clamp" }
  );
  const gateR = rev(steps.gate);
  // scan line runs while the douane checks criteria
  const scan = interpolate(
    frame,
    [steps.gate * fps, steps.douane * fps],
    [0, 1],
    { extrapolateLeft: "clamp", extrapolateRight: "clamp" }
  );
  const out = rev(steps.outputs);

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
            marginBottom: 18,
          }}
        >
          🛂 Le filtre
        </div>

        <div style={{ position: "relative", height: 180, marginTop: 40 }}>
          {/* moving thought */}
          <div
            style={{
              position: "absolute",
              top: 30,
              left: `${interpolate(travel, [0, 1], [2, 34])}%`,
              transform: "translateX(-50%)",
              background: T.violetSoft,
              color: T.bg,
              fontFamily,
              fontWeight: 800,
              fontSize: 24,
              padding: "12px 18px",
              borderRadius: 16,
              boxShadow: `0 0 24px ${T.violetSoft}88`,
              whiteSpace: "nowrap",
            }}
          >
            💭 une pensée
          </div>

          {/* the gate = you (revealed when "filtre" is said) */}
          <div
            style={{
              position: "absolute",
              top: 0,
              left: "50%",
              transform: `translateX(-50%) scale(${interpolate(
                gateR,
                [0, 1],
                [0.85, 1]
              )})`,
              opacity: gateR,
              width: 230,
              height: 150,
              borderRadius: 18,
              border: `3px solid ${T.cyan}`,
              background: `${T.surface2}`,
              boxShadow: scan > 0 ? `0 0 36px ${T.cyan}88` : "none",
              display: "flex",
              flexDirection: "column",
              alignItems: "center",
              justifyContent: "center",
            }}
          >
            <div style={{ fontSize: 46 }}>🛂</div>
            <div style={{ fontFamily, fontWeight: 800, fontSize: 22, color: T.cyan }}>
              TOI = la barrière
            </div>
            <div
              style={{
                position: "absolute",
                top: `${interpolate(scan, [0, 1], [6, 88])}%`,
                left: 8,
                right: 8,
                height: 4,
                background: T.cyan,
                opacity: scan > 0 && scan < 1 ? 0.9 : 0,
                borderRadius: 2,
              }}
            />
          </div>
        </div>

        {/* two outputs (revealed when he says we choose to keep / let pass) */}
        <div
          style={{
            display: "flex",
            gap: 22,
            marginTop: 26,
            opacity: out,
            transform: `translateY(${interpolate(out, [0, 1], [24, 0])}px)`,
          }}
        >
          {[
            { mark: "✓", label: "Je la garde", color: T.green },
            { mark: "✕", label: "Je la laisse passer", color: T.muted },
          ].map((o) => (
            <div
              key={o.label}
              style={{
                flex: 1,
                background: T.surface2,
                border: `2px solid ${o.color}`,
                borderRadius: 18,
                padding: "18px 14px",
                textAlign: "center",
              }}
            >
              <div style={{ fontSize: 40, color: o.color, fontWeight: 900 }}>
                {o.mark}
              </div>
              <div
                style={{
                  fontFamily,
                  fontWeight: 800,
                  fontSize: 25,
                  color: T.text,
                  marginTop: 4,
                }}
              >
                {o.label}
              </div>
            </div>
          ))}
        </div>
      </div>
    </AbsoluteFill>
  );
};
