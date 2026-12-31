# Canvas Fallback Pattern for Simple Sparklines

## When to Use This Pattern

When uPlot causes persistent DOM integration errors like:
- "can't access property 'contains', t is undefined"
- "can't access property 'contains', X is undefined" where X is undefined

These errors typically occur when:
1. uPlot tries to access a parent element that doesn't exist
2. The container element isn't properly in the DOM when uPlot initializes
3. uPlot's internal state gets corrupted after destroy/recreate cycles

**Resolution:** For simple sparklines (single line, no complex interactions), a pure canvas approach with manual hover handling is more reliable and avoids external dependencies.

## Pattern: Canvas Sparkline with Hover Tooltip

```javascript
function drawSparkline(containerId, data, color = '#58a6ff', label = 'Value') {
    const container = document.getElementById(containerId);
    if (!container) return;
    
    // Clear and create canvas
    container.innerHTML = '';
    const canvas = document.createElement('canvas');
    canvas.className = 'sparkline-canvas';
    canvas.width = container.clientWidth || 400;
    canvas.height = 100;
    container.appendChild(canvas);
    
    // Add tooltip div
    const tooltip = document.createElement('div');
    tooltip.className = 'sparkline-tooltip';
    tooltip.style.display = 'none';
    container.appendChild(tooltip);
    
    if (!data || data.length < 2) {
        const ctx = canvas.getContext('2d');
        ctx.fillStyle = '#6e7681';
        ctx.font = '12px -apple-system, sans-serif';
        ctx.fillText('No data yet', 10, 50);
        return;
    }
    
    const ctx = canvas.getContext('2d');
    const width = canvas.width;
    const height = canvas.height;
    const padding = { top: 10, right: 50, bottom: 25, left: 10 };
    const chartWidth = width - padding.left - padding.right;
    const chartHeight = height - padding.top - padding.bottom;
    
    // Calculate bounds with padding
    const yMin = Math.min(...data);
    const yMax = Math.max(...data);
    const yRange = yMax - yMin || 1;
    const yPadding = yRange * 0.1;
    const yLow = yMin - yPadding;
    const yHigh = yMax + yPadding;
    
    // Helper functions
    const getX = (i) => padding.left + (i / (data.length - 1)) * chartWidth;
    const getY = (val) => padding.top + chartHeight - ((val - yLow) / (yHigh - yLow)) * chartHeight;
    
    // Draw grid lines (subtle)
    ctx.strokeStyle = '#21262d';
    ctx.lineWidth = 1;
    for (let i = 0; i <= 4; i++) {
        const y = padding.top + (chartHeight / 4) * i;
        ctx.beginPath();
        ctx.moveTo(padding.left, y);
        ctx.lineTo(width - padding.right, y);
        ctx.stroke();
    }
    
    // Draw line
    ctx.beginPath();
    ctx.strokeStyle = color;
    ctx.lineWidth = 2;
    data.forEach((val, i) => {
        const x = getX(i);
        const y = getY(val);
        if (i === 0) ctx.moveTo(x, y);
        else ctx.lineTo(x, y);
    });
    ctx.stroke();
    
    // Draw Y-axis labels (right side)
    ctx.fillStyle = '#6e7681';
    ctx.font = '10px -apple-system, sans-serif';
    ctx.textAlign = 'right';
    for (let i = 0; i <= 4; i++) {
        const val = yLow + (yHigh - yLow) * (1 - i / 4);
        const y = padding.top + (chartHeight / 4) * i;
        let label;
        if (val >= 1000) label = `${(val/1000).toFixed(1)}k`;
        else label = Math.round(val).toString();
        ctx.fillText(label, width - 5, y + 3);
    }
    
    // Draw X-axis labels (bottom, whole hours only)
    ctx.textAlign = 'center';
    data.forEach((_, i) => {
        const readingsAgo = data.length - 1 - i;
        const hoursAgo = readingsAgo * 20 / 60;  // assuming 20-minute cadence
        if (hoursAgo % 1 === 0 && hoursAgo <= 72) {
            const x = getX(i);
            const label = hoursAgo === 0 ? 'now' : `${Math.round(hoursAgo)}h`;
            ctx.fillText(label, x, height - 5);
        }
    });
    
    // Hover functionality
    canvas.addEventListener('mousemove', (e) => {
        const rect = canvas.getBoundingClientRect();
        const mouseX = e.clientX - rect.left;
        
        // Find closest data point
        let closestIdx = 0;
        let closestDist = Infinity;
        data.forEach((_, i) => {
            const x = getX(i);
            const dist = Math.abs(mouseX - x);
            if (dist < closestDist) {
                closestDist = dist;
                closestIdx = i;
            }
        });
        
        const val = data[closestIdx];
        const readingsAgo = data.length - 1 - closestIdx;
        const minsAgo = readingsAgo * 20;
        let timeLabel;
        if (minsAgo === 0) timeLabel = 'now';
        else if (minsAgo < 60) timeLabel = `${minsAgo}m ago`;
        else timeLabel = `${Math.round(minsAgo/60)}h ago`;
        
        let valLabel;
        if (label.includes('Cache')) valLabel = `${val.toFixed(1)}%`;
        else if (val >= 1000) valLabel = `${(val/1000).toFixed(1)}k t/s`;
        else valLabel = `${val} t/s`;
        
        tooltip.innerHTML = `<span class="tooltip-time">${timeLabel}</span><span class="tooltip-val">${valLabel}</span>`;
        tooltip.style.display = 'block';
        tooltip.style.left = `${getX(closestIdx) + 10}px`;
        tooltip.style.top = '5px';
    });
    
    canvas.addEventListener('mouseleave', () => {
        tooltip.style.display = 'none';
    });
}
```

## CSS for Tooltip

```css
.sparkline-tooltip {
    position: absolute;
    display: none;
    background: #0d1117;
    border: 1px solid #30363d;
    border-radius: 4px;
    padding: 4px 8px;
    font-size: 11px;
    color: #e6edf3;
    pointer-events: none;
    z-index: 100;
    white-space: nowrap;
    box-shadow: 0 2px 8px rgba(0, 0, 0, 0.3);
}

.sparkline-tooltip .tooltip-time {
    color: #8b949e;
    margin-right: 6px;
}

.sparkline-tooltip .tooltip-val {
    color: #e6edf3;
    font-weight: 500;
}
```

## Key Differences from uPlot

| Aspect | uPlot | Canvas Fallback |
|--------|-------|-----------------|
| Dependencies | External library | None |
| DOM integration | Complex, can fail | Simple, reliable |
| Customization | Config-based | Full control |
| Hover tooltips | Built-in | Manual implementation |
| Maintenance | Library updates | Self-contained |

## When to Prefer Canvas

1. Simple sparklines (single line)
2. No zoom/pan requirements
3. Limited data points (<1000)
4. uPlot integration fails repeatedly
5. Minimal dependencies desired

## When to Stick with uPlot

1. Complex multi-series charts
2. Zoom/pan interactions needed
3. Large datasets requiring decimation
4. Existing uPlot integration works
