// What one frame shows, in tile coordinates, independent of where it came from: the live API or a run's review record.
export interface SceneTerrain {
  width: number;
  height: number;
  grid: ReadonlyArray<ReadonlyArray<number>>;
}

export interface SceneObjects {
  groundItems: ReadonlyArray<{ x: number; y: number; count: number }>;
  buildings: ReadonlyArray<{ x: number; y: number; type: string }>;
  nodes: ReadonlyArray<{ x: number; y: number; type: string; available: boolean }>;
}

export interface SceneBody {
  id: number;
  kind: string;
  x: number;
  y: number;
  hp: number;
  maxHp: number;
  color: string;
  ringColor: string;
  /** How far along a looting body is, 0 to 1; null shows no bar. */
  lootRatio: number | null;
}
