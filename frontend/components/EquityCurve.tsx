type Point = {
  day: string;
  equity: number;
};

export function EquityCurve({ data }: { data: Point[] }) {
  const width = 640;
  const height = 260;
  const padding = 24;
  const values = data.map((point) => point.equity);
  const min = Math.min(...values);
  const max = Math.max(...values);
  const span = Math.max(1, max - min);
  const points = data.map((point, index) => {
    const x = padding + (index / Math.max(1, data.length - 1)) * (width - padding * 2);
    const y = height - padding - ((point.equity - min) / span) * (height - padding * 2);
    return { ...point, x, y };
  });
  const path = points.map((point, index) => `${index === 0 ? "M" : "L"} ${point.x} ${point.y}`).join(" ");
  const area = `${path} L ${points[points.length - 1].x} ${height - padding} L ${points[0].x} ${height - padding} Z`;

  return (
    <div className="h-72 w-full">
      <svg aria-label="Paper equity curve" className="h-full w-full" viewBox={`0 0 ${width} ${height}`} role="img">
        <path d={area} fill="#047C7A" opacity="0.08" />
        <path d={path} fill="none" stroke="#047C7A" strokeLinecap="round" strokeWidth="3" />
        {points.map((point) => (
          <g key={point.day}>
            <circle cx={point.x} cy={point.y} fill="#047C7A" r="4" />
            <text fill="#627184" fontSize="12" textAnchor="middle" x={point.x} y={height - 4}>
              {point.day}
            </text>
          </g>
        ))}
        <text fill="#627184" fontSize="12" x="8" y="18">
          ${max.toLocaleString()}
        </text>
        <text fill="#627184" fontSize="12" x="8" y={height - 30}>
          ${min.toLocaleString()}
        </text>
      </svg>
    </div>
  );
}
