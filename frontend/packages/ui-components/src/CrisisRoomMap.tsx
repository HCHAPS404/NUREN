import * as d3 from "d3";
import { useEffect, useRef } from "react";
import { MTS_COLOR, type MTSLevel } from "./tokens";

export interface PatientNode {
  id: string;
  token: string;
  urgency_score: number;
  mts_level: MTSLevel;
  spo2: number;
  heart_rate: number;
  wait_minutes: number;
  active_alert: boolean;
  bed_position: { x: number; y: number };
}

interface Props {
  patients: PatientNode[];
  onPatientSelect: (token: string) => void;
  width?: number;
  height?: number;
}

export function CrisisRoomMap({ patients, onPatientSelect, width = 800, height = 500 }: Props) {
  const svgRef = useRef<SVGSVGElement>(null);

  useEffect(() => {
    if (!svgRef.current) return;
    const svg = d3.select(svgRef.current);
    svg.selectAll("*").remove();

    const groups = svg
      .selectAll<SVGGElement, PatientNode>("g.patient-node")
      .data(patients, (d) => d.id)
      .enter()
      .append("g")
      .attr("class", "patient-node")
      .attr("transform", (d) => `translate(${d.bed_position.x}, ${d.bed_position.y})`)
      .style("cursor", "pointer")
      .on("click", (_, d) => onPatientSelect(d.token));

    groups
      .append("circle")
      .attr("r", (d) => 20 + (d.urgency_score / 100) * 40)
      .attr("fill", (d) => MTS_COLOR[d.mts_level])
      .attr("opacity", 0.85);

    groups
      .filter((d) => d.active_alert)
      .append("circle")
      .attr("r", (d) => 20 + (d.urgency_score / 100) * 40)
      .attr("fill", "none")
      .attr("stroke", (d) => MTS_COLOR[d.mts_level])
      .attr("stroke-width", 3)
      .attr("class", "pulse-ring");

    groups
      .append("title")
      .text(
        (d) =>
          `SpO2: ${d.spo2}% | HR: ${d.heart_rate} bpm | Wait: ${d.wait_minutes}min`,
      );

    groups
      .append("text")
      .attr("text-anchor", "middle")
      .attr("dy", "0.35em")
      .attr("fill", "white")
      .attr("font-weight", 700)
      .attr("font-size", 14)
      .text((d) => Math.round(d.urgency_score));
  }, [patients, onPatientSelect]);

  return (
    <svg
      ref={svgRef}
      className="crisis-room-canvas"
      width={width}
      height={height}
      style={{ background: "var(--color-surface)", borderRadius: "var(--radius-md)" }}
    />
  );
}
