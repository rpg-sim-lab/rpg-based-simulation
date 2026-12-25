// What only the review page draws over the shared scene: the followed body's trail and target line, and the signs for what just happened.
import { CELL_SIZE } from '@/constants/colors';

export type Point = readonly [number, number];
export type SignKind = 'birth' | 'death' | 'fight';
export interface Sign { kind: SignKind; x: number; y: number }

const SIGNS: Record<SignKind, { letter: string; color: string }> = {
  birth: { letter: '+', color: '#34d399' },
  death: { letter: '×', color: '#f87171' },
  fight: { letter: '!', color: '#fbbf24' },
};

const centre = ([x, y]: Point): [number, number] => [x * CELL_SIZE + CELL_SIZE / 2, y * CELL_SIZE + CELL_SIZE / 2];

function path(ctx: CanvasRenderingContext2D, points: ReadonlyArray<Point>, style: string, dash: number[]): void {
  if (points.length < 2) return;
  ctx.beginPath();
  points.forEach((point, i) => (i ? ctx.lineTo(...centre(point)) : ctx.moveTo(...centre(point))));
  ctx.strokeStyle = style;
  ctx.lineWidth = 1.5;
  ctx.setLineDash(dash);
  ctx.stroke();
  ctx.setLineDash([]);
}

/** The trail is one unbroken stretch of recorded ticks: the caller cuts it at a gap. */
export function drawFocus(ctx: CanvasRenderingContext2D, trail: ReadonlyArray<Point>, from: Point | null, target: Point | null): void {
  path(ctx, trail, 'rgba(255,255,255,0.5)', []);
  if (from && target) path(ctx, [from, target], '#60a5fa', [4, 3]);
}

export interface PeopleMark { x: number; y: number; color: string }

/** A small square in the corner of a body's tile, in its people's colour. */
export function drawPeoples(ctx: CanvasRenderingContext2D, marks: ReadonlyArray<PeopleMark>): void {
  const size = CELL_SIZE * 0.3;
  for (const mark of marks) {
    ctx.fillStyle = mark.color;
    ctx.fillRect(mark.x * CELL_SIZE, mark.y * CELL_SIZE, size, size);
    ctx.strokeStyle = '#ffffff';
    ctx.lineWidth = 1;
    ctx.strokeRect(mark.x * CELL_SIZE, mark.y * CELL_SIZE, size, size);
  }
}

export function drawMarks(ctx: CanvasRenderingContext2D, signs: ReadonlyArray<Sign>): void {
  ctx.font = 'bold 14px monospace';
  ctx.textAlign = 'center';
  for (const sign of signs) {
    const [cx, cy] = centre([sign.x, sign.y]);
    ctx.fillStyle = SIGNS[sign.kind].color;
    ctx.fillText(SIGNS[sign.kind].letter, cx, cy - CELL_SIZE * 0.55);
  }
}
