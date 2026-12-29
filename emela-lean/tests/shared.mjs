import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";

const { $eq } = await import(pathToFileURL(process.argv[2]));

function compare(depth, shape, nan, floats, array) {
  const nodes = [nan === 0 ? NaN : 0, nan === 1 ? NaN : 1];
  let reads = 0;
  for (let i = 2; i < depth + 2; i++) {
    const left = shape === 4 ? 0 : shape === 2 ? i - 2 : i - 1;
    const right = shape === 3 ? 0 : shape === 1 ? i - 2 : i - 1;
    const pair = array ? [] : {};
    Object.defineProperty(pair, array ? 0 : "first", {
      enumerable: true,
      get() {
        // The same field is read once on each side of the comparison.
        if (++reads > 16 * depth) throw new Error("exceeded traversal bound");
        return nodes[left];
      },
    });
    pair[array ? 1 : "second"] = nodes[right];
    nodes.push(pair);
  }
  const root = nodes.at(-1);
  return [$eq(root, root, floats), reads / 2];
}

for (const line of readFileSync(0, "utf8").trim().split("\n")) {
  const [depth, shape, nan, floats] = line.split(" ");
  const args = [Number(depth), Number(shape), Number(nan), floats === "true"];
  for (const array of [true, false]) {
    const [value, count] = compare(...args, array);
    console.log(line, value, count);
  }
}
