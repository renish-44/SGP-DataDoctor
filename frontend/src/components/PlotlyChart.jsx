import React, { useEffect, useRef } from "react";
import Plotly from "plotly.js-dist-min";

export default function PlotlyChart({ figure, height = 430, onReady }) {
  const containerRef = useRef(null);

  useEffect(() => {
    const el = containerRef.current;
    if (!el || !figure) return;

    const layout = {
      ...(figure.layout || {}),
      autosize: true,
      height,
    };

    Plotly.react(el, figure.data || [], layout, {
      responsive: true,
      displaylogo: false,
      modeBarButtonsToRemove: ["lasso2d", "select2d"],
    }).then(() => {
      if (onReady) onReady(el);
    });

    const handleResize = () => Plotly.Plots.resize(el);
    window.addEventListener("resize", handleResize);
    return () => {
      window.removeEventListener("resize", handleResize);
    };
  }, [figure, height, onReady]);

  if (!figure) return null;

  return <div ref={containerRef} className="w-full" style={{ minHeight: height }} />;
}

export const exportPlotlyImage = async (el, filename = "datadoctor_chart.png") => {
  if (!el) return;
  await Plotly.downloadImage(el, {
    format: "png",
    width: 1200,
    height: 700,
    filename: filename.replace(/\.png$/i, ""),
  });
};
