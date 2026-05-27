"use client";

import { OrderStateValues, type OrderEvent, type OrderState } from "@/lib/types";
import { TRANSITIONS, nextState } from "@/lib/state-machine";

const NODES: Record<OrderState, { x: number; y: number }> = {
  Pending: { x: 280, y: 30 },
  OnHold: { x: 130, y: 110 },
  PendingPayment: { x: 280, y: 110 },
  Cancelled: { x: 560, y: 110 },
  Confirmed: { x: 280, y: 190 },
  Processing: { x: 430, y: 190 },
  Shipped: { x: 580, y: 190 },
  Delivered: { x: 580, y: 270 },
  Returning: { x: 430, y: 270 },
  Returned: { x: 280, y: 270 },
  Refunded: { x: 130, y: 270 },
};

type EdgeKind = "normal" | "issue" | "cancel";
type Edge = { from: OrderState; to: OrderState; event: OrderEvent; kind: EdgeKind };

const EVENT_KIND: Record<OrderEvent, EdgeKind> = {
  pendingBiometricalVerification: "issue",
  noVerificationNeeded: "normal",
  biometricalVerificationSuccessful: "normal",
  paymentSuccessful: "normal",
  preparingShipment: "normal",
  itemDispatched: "normal",
  itemReceivedByCustomer: "normal",
  deliveryIssue: "issue",
  returnInitiatedByCustomer: "normal",
  itemReceivedBack: "normal",
  refundProcessed: "normal",
  paymentFailed: "cancel",
  verificationFailed: "cancel",
  orderCancelledByUser: "cancel",
  orderCancelled: "cancel",
};

const EDGE_COLORS: Record<EdgeKind, string> = {
  normal: "#16a34a",
  issue: "#d97706",
  cancel: "#dc2626",
};
const EDGE_MUTED = "rgb(var(--fg-subtle))";

type StateTone = { fill: string; stroke: string; text: string };
const STATE_TONES: Record<OrderState, StateTone> = {
  Pending: { fill: "#fef3c7", stroke: "#d97706", text: "#78350f" },
  OnHold: { fill: "#fef3c7", stroke: "#d97706", text: "#78350f" },
  PendingPayment: { fill: "#fef3c7", stroke: "#d97706", text: "#78350f" },
  Confirmed: { fill: "#e0e7ff", stroke: "#4f46e5", text: "#312e81" },
  Processing: { fill: "#e0e7ff", stroke: "#4f46e5", text: "#312e81" },
  Shipped: { fill: "#e0e7ff", stroke: "#4f46e5", text: "#312e81" },
  Delivered: { fill: "#d1fae5", stroke: "#059669", text: "#064e3b" },
  Returning: { fill: "#f1f5f9", stroke: "#475569", text: "#0f172a" },
  Returned: { fill: "#f1f5f9", stroke: "#475569", text: "#0f172a" },
  Refunded: { fill: "#d1fae5", stroke: "#059669", text: "#064e3b" },
  Cancelled: { fill: "#ffe4e6", stroke: "#e11d48", text: "#881337" },
};

const EDGES: Edge[] = Object.entries(TRANSITIONS).map(([k, to]) => {
  const [from, event] = k.split("::") as [OrderState, OrderEvent];
  return { from, to, event, kind: EVENT_KIND[event] };
});

const NODE_W = 110;
const NODE_H = 34;

function edgePoints(from: OrderState, to: OrderState) {
  const f = NODES[from];
  const t = NODES[to];
  const dx = t.x - f.x;
  const dy = t.y - f.y;
  const angle = Math.atan2(dy, dx);

  const w = NODE_W / 2;
  const h = NODE_H / 2;
  const cos = Math.cos(angle);
  const sin = Math.sin(angle);
  const tx = Math.abs(cos) < 1e-6 ? Infinity : w / Math.abs(cos);
  const ty = Math.abs(sin) < 1e-6 ? Infinity : h / Math.abs(sin);
  const dist = Math.min(tx, ty);

  return {
    x1: f.x + cos * (dist + 4),
    y1: f.y + sin * (dist + 4),
    x2: t.x - cos * (dist + 6),
    y2: t.y - sin * (dist + 6),
  };
}

export function StateMachineDiagram({
  currentState,
}: {
  currentState: OrderState;
}) {
  const universalCancelTarget = nextState(currentState, "orderCancelledByUser");
  const hasExplicitCancelEdge = EDGES.some(
    (edge) => edge.from === currentState && edge.event === "orderCancelledByUser",
  );
  const showUniversalCancelEdge =
    universalCancelTarget === "Cancelled" &&
    currentState !== "Cancelled" &&
    !hasExplicitCancelEdge;

  const dynamicEdges: Edge[] = showUniversalCancelEdge
    ? [
        {
          from: currentState,
          to: "Cancelled",
          event: "orderCancelledByUser",
          kind: "cancel",
        },
      ]
    : [];
  const allEdges = [...EDGES, ...dynamicEdges];

  const reachableStates = new Set(
    allEdges.filter((e) => e.from === currentState).map((e) => e.to),
  );

  return (
    <div className="overflow-x-auto rounded-xl border border-border bg-bg-subtle/30 p-4 sm:p-6">
      <svg
        viewBox="0 0 720 320"
        className="mx-auto block w-full min-w-[640px] max-w-3xl"
        role="img"
        aria-label={`Order state machine, currently in ${currentState}`}
      >
        <defs>
          <marker
            id="arrow-muted"
            viewBox="0 0 10 10"
            refX="9"
            refY="5"
            markerWidth="6"
            markerHeight="6"
            orient="auto-start-reverse"
          >
            <path d="M 0 0 L 10 5 L 0 10 z" fill={EDGE_MUTED} />
          </marker>
          {Object.entries(EDGE_COLORS).map(([kind, color]) => (
            <marker
              key={kind}
              id={`arrow-${kind}`}
              viewBox="0 0 10 10"
              refX="9"
              refY="5"
              markerWidth="6"
              markerHeight="6"
              orient="auto-start-reverse"
            >
              <path d="M 0 0 L 10 5 L 0 10 z" fill={color} />
            </marker>
          ))}
        </defs>

        <g fill="none">
          {allEdges.map((edge, idx) => {
            const p = edgePoints(edge.from, edge.to);
            const isActive = edge.from === currentState;
            const color = EDGE_COLORS[edge.kind];
            return (
              <line
                key={idx}
                x1={p.x1}
                y1={p.y1}
                x2={p.x2}
                y2={p.y2}
                stroke={isActive ? color : EDGE_MUTED}
                strokeWidth={isActive ? 2.25 : 1.2}
                strokeOpacity={isActive ? 0.95 : 0.5}
                strokeDasharray={
                  edge.event === "orderCancelledByUser" && edge.from === currentState
                    ? "5 4"
                    : undefined
                }
                markerEnd={isActive ? `url(#arrow-${edge.kind})` : "url(#arrow-muted)"}
              />
            );
          })}
        </g>

        <g>
          {OrderStateValues.map((state) => {
            const pos = NODES[state];
            const tone = STATE_TONES[state];
            const isCurrent = state === currentState;
            const isReachable = reachableStates.has(state);

            const fill = isCurrent
              ? tone.fill
              : isReachable
                ? tone.fill
                : "rgb(var(--bg))";
            const stroke = isCurrent
              ? tone.stroke
              : isReachable
                ? tone.stroke
                : "rgb(var(--border))";
            const text = isCurrent || isReachable ? tone.text : "rgb(var(--fg))";

            return (
              <g
                key={state}
                transform={`translate(${pos.x - NODE_W / 2}, ${pos.y - NODE_H / 2})`}
              >
                {isCurrent && (
                  <rect
                    x={-5}
                    y={-5}
                    width={NODE_W + 10}
                    height={NODE_H + 10}
                    rx={9}
                    ry={9}
                    fill={tone.stroke}
                    fillOpacity={0.2}
                    className="animate-pulse-subtle"
                  />
                )}
                <rect
                  width={NODE_W}
                  height={NODE_H}
                  rx={6}
                  ry={6}
                  fill={fill}
                  stroke={stroke}
                  fillOpacity={isCurrent ? 1 : isReachable ? 0.45 : 1}
                  strokeOpacity={isCurrent ? 1 : isReachable ? 0.65 : 1}
                  strokeWidth={isCurrent ? 2.25 : isReachable ? 1.6 : 1.2}
                />
                <text
                  x={NODE_W / 2}
                  y={NODE_H / 2 + 4}
                  textAnchor="middle"
                  className="text-[11px] font-semibold tracking-tight"
                  fill={text}
                  style={{ fontFamily: "var(--font-geist-sans), sans-serif" }}
                >
                  {state}
                </text>
              </g>
            );
          })}
        </g>
      </svg>

      <div className="mt-4 text-center">
        <p className="text-xs text-fg-subtle">
          Universal cancel: any non-terminal state -{">"}{" "}
          <code className="font-mono text-[10px]">orderCancelledByUser</code> -{">"}
          Cancelled
        </p>
      </div>
    </div>
  );
}
