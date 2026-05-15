export interface SHAPItem {
  feature: string;
  shap_value: number;
  feature_value?: number;
}

interface Props {
  items: SHAPItem[];
  width?: number;
}

export function SHAPPlot({ items, width = 360 }: Props) {
  const max = Math.max(...items.map((i) => Math.abs(i.shap_value)), 0.1);
  return (
    <div style={{ width, display: "grid", gap: 6 }}>
      {items.map((item) => {
        const pct = (Math.abs(item.shap_value) / max) * 100;
        const positive = item.shap_value > 0;
        return (
          <div key={item.feature}>
            <div style={{ display: "flex", justifyContent: "space-between", fontSize: 12 }}>
              <span style={{ fontFamily: "var(--font-mono)" }}>{item.feature}</span>
              <span style={{ color: "var(--color-text-muted)" }}>
                {item.shap_value.toFixed(3)}
              </span>
            </div>
            <div
              style={{
                display: "flex",
                height: 8,
                background: "var(--color-border)",
                borderRadius: 4,
                overflow: "hidden",
              }}
            >
              <div
                style={{
                  width: `${pct}%`,
                  background: positive ? "var(--alert-critical)" : "var(--alert-normal)",
                }}
              />
            </div>
          </div>
        );
      })}
    </div>
  );
}
