// The drawing the live map and the review page share. Every function takes plain scene records and a 2D context; none reads React state.
import { CELL_SIZE, LOOT_COLOR, RESOURCE_COLORS } from '@/constants/colors';
import type { TerrainPalette } from '@/constants/terrainPalette';
import type { SceneBody, SceneObjects, SceneTerrain } from '@/lib/scene/types';

/** The tiles and the grid lines, on a canvas already sized to the map. */
export function drawTerrain(ctx: CanvasRenderingContext2D, terrain: SceneTerrain, palette: TerrainPalette): void {
  const w = terrain.width * CELL_SIZE;
  const h = terrain.height * CELL_SIZE;
  ctx.clearRect(0, 0, w, h);

  for (let y = 0; y < terrain.height; y++) {
    for (let x = 0; x < terrain.width; x++) {
      const tile = terrain.grid[y][x];
      ctx.fillStyle = palette.fill(tile);
      ctx.fillRect(x * CELL_SIZE, y * CELL_SIZE, CELL_SIZE, CELL_SIZE);
    }
  }

  // Grid lines
  ctx.strokeStyle = 'rgba(255,255,255,0.03)';
  ctx.lineWidth = 0.5;
  for (let x = 0; x <= terrain.width; x++) {
    ctx.beginPath();
    ctx.moveTo(x * CELL_SIZE, 0);
    ctx.lineTo(x * CELL_SIZE, h);
    ctx.stroke();
  }
  for (let y = 0; y <= terrain.height; y++) {
    ctx.beginPath();
    ctx.moveTo(0, y * CELL_SIZE);
    ctx.lineTo(w, y * CELL_SIZE);
    ctx.stroke();
  }
}

/** Ground items, buildings and resource nodes. `visibleSet` null shows everything; buildings are always shown. */
export function drawObjects(ctx: CanvasRenderingContext2D, { groundItems, buildings, nodes }: SceneObjects, visibleSet: ReadonlySet<string> | null): void {
  // Draw ground items
  for (const gi of groundItems) {
    // If spectating, only show loots within vision
    if (visibleSet && !visibleSet.has(`${gi.x},${gi.y}`)) continue;

    const cx = gi.x * CELL_SIZE + CELL_SIZE / 2;
    const cy = gi.y * CELL_SIZE + CELL_SIZE / 2;
    const size = CELL_SIZE * 0.28;

    ctx.save();
    ctx.shadowColor = LOOT_COLOR;
    ctx.shadowBlur = 4;
    // Draw as a small diamond
    ctx.beginPath();
    ctx.moveTo(cx, cy - size);
    ctx.lineTo(cx + size, cy);
    ctx.lineTo(cx, cy + size);
    ctx.lineTo(cx - size, cy);
    ctx.closePath();
    ctx.fillStyle = LOOT_COLOR;
    ctx.fill();
    ctx.restore();

    // Item count badge
    if (gi.count > 1) {
      ctx.fillStyle = '#fff';
      ctx.font = 'bold 7px monospace';
      ctx.textAlign = 'center';
      ctx.fillText(`${gi.count}`, cx, cy + 3);
    }
  }

  // Draw building markers
  const bColors: Record<string, string> = { store: '#38bdf8', blacksmith: '#f59e0b', guild: '#818cf8', class_hall: '#c084fc', inn: '#fb923c' };
  const bLabels: Record<string, string> = { store: 'S', blacksmith: 'B', guild: 'G', class_hall: 'C', inn: 'I' };
  for (const b of buildings) {
    const bx = b.x * CELL_SIZE;
    const by = b.y * CELL_SIZE;
    const bc = bColors[b.type] || '#fff';
    ctx.fillStyle = bc;
    ctx.globalAlpha = 0.35;
    ctx.fillRect(bx, by, CELL_SIZE, CELL_SIZE);
    ctx.globalAlpha = 1.0;
    ctx.strokeStyle = bc;
    ctx.lineWidth = 1.5;
    ctx.strokeRect(bx + 1, by + 1, CELL_SIZE - 2, CELL_SIZE - 2);
    ctx.fillStyle = '#fff';
    ctx.font = 'bold 9px monospace';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText(bLabels[b.type] || '?', bx + CELL_SIZE / 2, by + CELL_SIZE / 2);
  }
  ctx.textBaseline = 'alphabetic';

  // Draw resource nodes
  for (const rn of nodes) {
    if (visibleSet && !visibleSet.has(`${rn.x},${rn.y}`)) continue;
    const rx = rn.x * CELL_SIZE;
    const ry = rn.y * CELL_SIZE;
    const rc = RESOURCE_COLORS[rn.type] || '#7dd3a0';
    if (rn.available) {
      ctx.fillStyle = rc;
      ctx.globalAlpha = 0.5;
      ctx.fillRect(rx + 2, ry + 2, CELL_SIZE - 4, CELL_SIZE - 4);
      ctx.globalAlpha = 1.0;
      ctx.strokeStyle = rc;
      ctx.lineWidth = 1;
      ctx.strokeRect(rx + 2, ry + 2, CELL_SIZE - 4, CELL_SIZE - 4);
    } else {
      ctx.fillStyle = '#4a5568';
      ctx.globalAlpha = 0.3;
      ctx.fillRect(rx + 3, ry + 3, CELL_SIZE - 6, CELL_SIZE - 6);
      ctx.globalAlpha = 1.0;
    }
  }
}

/** The bodies with their rings, health bars and ids. The selected body is shown even outside `visibleSet`. */
export function drawBodies(ctx: CanvasRenderingContext2D, bodies: ReadonlyArray<SceneBody>, selectedId: number | null, visibleSet: ReadonlySet<string> | null): void {
  // Draw entities
  for (const ent of bodies) {
    // If spectating, only draw entities within the spectated entity's vision
    if (visibleSet && ent.id !== selectedId) {
      if (!visibleSet.has(`${ent.x},${ent.y}`)) continue;
    }

    const cx = ent.x * CELL_SIZE + CELL_SIZE / 2;
    const cy = ent.y * CELL_SIZE + CELL_SIZE / 2;
    const isHero = ent.kind === 'hero';
    const isSelected = ent.id === selectedId;
    const { color, ringColor } = ent;

    if (isHero) {
      const size = CELL_SIZE * 0.45;
      ctx.save();
      ctx.shadowColor = '#fbbf24';
      ctx.shadowBlur = 6;
      ctx.beginPath();
      ctx.moveTo(cx, cy - size);
      ctx.lineTo(cx + size, cy);
      ctx.lineTo(cx, cy + size);
      ctx.lineTo(cx - size, cy);
      ctx.closePath();
      ctx.fillStyle = color;
      ctx.fill();
      ctx.restore();

      ctx.beginPath();
      ctx.moveTo(cx, cy - size - 1.5);
      ctx.lineTo(cx + size + 1.5, cy);
      ctx.lineTo(cx, cy + size + 1.5);
      ctx.lineTo(cx - size - 1.5, cy);
      ctx.closePath();
      ctx.strokeStyle = ringColor;
      ctx.lineWidth = 1.5;
      ctx.stroke();
    } else {
      const radius = CELL_SIZE * 0.35;
      ctx.beginPath();
      ctx.arc(cx, cy, radius, 0, Math.PI * 2);
      ctx.fillStyle = color;
      ctx.fill();
      ctx.beginPath();
      ctx.arc(cx, cy, radius + 1.5, 0, Math.PI * 2);
      ctx.strokeStyle = ringColor;
      ctx.lineWidth = 1.5;
      ctx.stroke();
    }

    if (isSelected) {
      ctx.beginPath();
      ctx.arc(cx, cy, CELL_SIZE * 0.55, 0, Math.PI * 2);
      ctx.strokeStyle = '#fff';
      ctx.lineWidth = 2;
      ctx.setLineDash([3, 3]);
      ctx.stroke();
      ctx.setLineDash([]);
    }

    // HP bar
    const barW = CELL_SIZE - 2;
    const barH = 2;
    const barX = ent.x * CELL_SIZE + 1;
    const barY = ent.y * CELL_SIZE - 4;
    const hpRatio = Math.max(0, ent.hp / ent.maxHp);
    ctx.fillStyle = 'rgba(0,0,0,0.6)';
    ctx.fillRect(barX, barY, barW, barH);
    const hpCol = hpRatio > 0.5 ? '#34d399' : hpRatio > 0.25 ? '#fbbf24' : '#f87171';
    ctx.fillStyle = hpCol;
    ctx.fillRect(barX, barY, barW * hpRatio, barH);

    // ID label
    ctx.fillStyle = isHero ? '#fff' : 'rgba(255,255,255,0.7)';
    ctx.font = isHero ? 'bold 8px monospace' : '8px monospace';
    ctx.textAlign = 'center';
    ctx.fillText(`${ent.id}`, cx, cy + 3);

    // Loot progress bar (below HP bar, shown when entity is channeling loot)
    if (ent.lootRatio !== null) {
      const lpRatio = ent.lootRatio;
      const lpBarW = CELL_SIZE - 2;
      const lpBarH = 2;
      const lpBarX = ent.x * CELL_SIZE + 1;
      const lpBarY = ent.y * CELL_SIZE + CELL_SIZE + 1;
      ctx.fillStyle = 'rgba(0,0,0,0.6)';
      ctx.fillRect(lpBarX, lpBarY, lpBarW, lpBarH);
      ctx.fillStyle = '#a3e635';
      ctx.fillRect(lpBarX, lpBarY, lpBarW * lpRatio, lpBarH);
    }
  }
}
