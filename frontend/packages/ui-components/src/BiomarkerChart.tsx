import * as d3 from "d3";
import { useEffect, useRef } from "react";

export interface BiomarkerPoint {
  timestamp: string;
  value: number;
}

interface Props {
  metric: string;
  unit: string;
  data: BiomarkerPoint[];
  width?: number;
  height?: number;
  warningRange?: [number, number];
  criticalRange?: [number, number];
}

export function BiomarkerChart({
  metric,
  unit,
  data,
  width = 360,
  height = 120,
  warningRange,
  criticalRange,
}: Props) {
  const ref = useRef<SVGSVGElement>(null);

  useEffect(() => {
    if (!ref.current || data.length === 0) return;
    const svg = d3.select(ref.current);
    svg.selectAll("*").remove();
    const margin = { top: 16, right: 16, bottom: 22, left: 36 };
    const w = width - margin.left - margin.right;
    const h = height - margin.top - margin.bottom;

    const x = d3
      .scaleTime()
      .domain(d3.extent(data, (d) => new Date(d.timestamp)) as [Date, Date])
      .range([0, w]);
    const y = d3
      .scaleLinear()
      .domain(d3.extent(data, (d) => d.value) as [number, number])
      .nice()
      .range([h, 0]);

    const g = svg.append("g").attr("transform", `translate(${margin.left}, ${margin.top})`);

    if (warningRange) {
      g.append("rect")
        .attr("x", 0)
        .attr("y", y(warningRange[1]))
        .attr("width", w)
        .attr("height", Math.max(0, y(warningRange[0]) - y(warningRange[1])))
        .attr("fill", "var(--alert-warning)")
        .attr("opacity", 0.12);
    }
    if (criticalRange) {
      g.append("rect")
        .attr("x", 0)
        .attr("y", y(criticalRange[1]))
        .attr("width", w)
        .attr("height", Math.max(0, y(criticalRange[0]) - y(criticalRange[1])))
        .attr("fill", "var(--alert-critical)")
        .attr("opacity", 0.12);
    }

    const line = d3
      .line<BiomarkerPoint>()
      .x((d) => x(new Date(d.timestamp)))
      .y((d) => y(d.value))
      .curve(d3.curveMonotoneX);

    g.append("path")
      .datum(data)
      .attr("fill", "none")
      .attr("stroke", "var(--color-primary)")
      .attr("stroke-width", 2)
      .attr("d", line);

    g.append("g").attr("transform", `translate(0, ${h})`).call(d3.axisBottom(x).ticks(4));
    g.append("g").call(d3.axisLeft(y).ticks(3));
  }, [data, width, height, warningRange, criticalRange]);

  return (
    <div>
      <div style={{ fontSize: 12, color: "var(--color-text-muted)" }}>
        {metric} <span style={{ fontFamily: "var(--font-mono)" }}>({unit})</span>
      </div>
      <svg ref={ref} width={width} height={height} />
    </div>
  );
}
