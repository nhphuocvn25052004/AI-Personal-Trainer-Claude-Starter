import { useEffect, useRef, useState } from 'react'

import { formatNumber, formatWeek } from '../messages'

export type WeekValue = { weekStart: string; value: number }

const DEFAULT_WIDTH = 640
const LABEL_WIDTH = 52
const HEIGHT = 220
const TOP = 24
const BOTTOM = 28
const LEFT = 44

/** Mốc trục tròn số: 1, 2 hoặc 5 nhân lũy thừa của 10. */
function axisStep(max: number) {
  const rough = Math.max(max, 1) / 4
  const power = 10 ** Math.floor(Math.log10(rough))
  const step = [1, 2, 5, 10].find((m) => m * power >= rough)! * power
  return Math.max(step, 1)
}

/** Bề rộng thật của khung, để chữ và cột giữ nguyên kích thước trên mọi màn hình. */
function useWidth() {
  const ref = useRef<HTMLDivElement>(null)
  const [width, setWidth] = useState(DEFAULT_WIDTH)
  useEffect(() => {
    if (!ref.current || !('ResizeObserver' in window)) return
    const observer = new ResizeObserver(([entry]) => setWidth(entry.contentRect.width))
    observer.observe(ref.current)
    return () => observer.disconnect()
  }, [])
  return { ref, width }
}

/** Biểu đồ cột một chuỗi. Bảng số liệu tương đương nằm ngay dưới biểu đồ ở trang tiến độ. */
export function WeeklyChart({ data, unit }: { data: WeekValue[]; unit: string }) {
  const [active, setActive] = useState<number | null>(null)
  const { ref, width } = useWidth()
  const max = Math.max(...data.map((d) => d.value))
  const step = axisStep(max)
  const ceiling = Math.max(Math.ceil(max / step), 1) * step
  const ticks = Array.from({ length: Math.round(ceiling / step) + 1 }, (_, i) => i * step)

  const band = (width - LEFT) / data.length
  const barWidth = Math.max(Math.min(24, band - 4), 1)
  const base = HEIGHT - BOTTOM
  const y = (value: number) => base - (value / ceiling) * (base - TOP)
  const labelEvery = Math.ceil(LABEL_WIDTH / band)
  const shown = active === null ? null : data[active]

  return (
    <div className="chart" ref={ref}>
      <svg
        viewBox={`0 0 ${width} ${HEIGHT}`}
        role="group"
        aria-label={`Biểu đồ ${unit} theo tuần`}
        onPointerLeave={() => setActive(null)}
      >
        {ticks.map((tick) => (
          <g key={tick}>
            <line
              className={tick === 0 ? 'axis' : 'grid'}
              x1={LEFT}
              x2={width}
              y1={y(tick)}
              y2={y(tick)}
            />
            <text x={LEFT - 8} y={y(tick) + 4} textAnchor="end">
              {formatNumber(tick)}
            </text>
          </g>
        ))}
        {data.map((d, i) => {
          const x = LEFT + band * i + (band - barWidth) / 2
          const height = base - y(d.value)
          const r = Math.min(4, height, barWidth / 2)
          return (
            <g key={d.weekStart}>
              {d.value > 0 && (
                <path
                  className={active === i ? 'bar active' : 'bar'}
                  d={`M${x},${base} v${-(height - r)} q0,${-r} ${r},${-r} h${barWidth - 2 * r} q${r},0 ${r},${r} v${height - r} z`}
                />
              )}
              {(data.length - 1 - i) % labelEvery === 0 && (
                <text x={x + barWidth / 2} y={HEIGHT - 8} textAnchor="middle">
                  {formatWeek(d.weekStart)}
                </text>
              )}
              <rect
                className="hit"
                tabIndex={0}
                role="img"
                aria-label={`Tuần ${formatWeek(d.weekStart)}: ${formatNumber(d.value)} ${unit}`}
                x={LEFT + band * i}
                y={TOP}
                width={band}
                height={base - TOP}
                onPointerEnter={() => setActive(i)}
                onFocus={() => setActive(i)}
                onBlur={() => setActive(null)}
              />
            </g>
          )
        })}
      </svg>
      {shown && active !== null && (
        <div
          className="tooltip"
          aria-hidden="true"
          style={{
            left: `${((LEFT + band * (active + 0.5)) / width) * 100}%`,
            top: `${(y(shown.value) / HEIGHT) * 100}%`,
          }}
        >
          <strong>
            {formatNumber(shown.value)} {unit}
          </strong>
          <span>Tuần {formatWeek(shown.weekStart)}</span>
        </div>
      )}
    </div>
  )
}
