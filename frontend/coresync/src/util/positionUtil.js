import { width } from "./screenUtil";

const NODE_WIDTH = 150;
const NODE_HEIGHT = 130;
const NODE_GAP = 20;

/** Grid position of the index-th value card. Always at least one card per row (FE-12). */
export function calculateNodeCoordinates(index, screenWidth) {
  const perRow = Math.max(1, Math.round((screenWidth || width()) / (NODE_WIDTH + NODE_GAP * 1.5)));
  const column = index % perRow;
  const row = Math.floor(index / perRow);

  return [NODE_WIDTH * column + NODE_GAP, NODE_HEIGHT * row + NODE_GAP * (row + 1)];
}
