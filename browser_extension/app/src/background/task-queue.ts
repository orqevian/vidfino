const SESSION_KEY = "pendingTasks";

type TaskPayload = Record<string, unknown>;
type QueueEntry = {id: string; payload: TaskPayload};
let mutations: Promise<unknown> = Promise.resolve();
let inFlight: Promise<unknown[]> | null = null;

function mutate<T>(operation: () => Promise<T>): Promise<T> {
  const result = mutations.then(operation);
  mutations = result.catch(() => undefined);
  return result;
}

async function readQueue(): Promise<QueueEntry[]> {
  const data = await chrome.storage.session.get(SESSION_KEY);
  const items = data[SESSION_KEY];
  return Array.isArray(items) ? items.map(item =>
    typeof item?.id === "string" && item?.payload && typeof item.payload === "object"
      ? item as QueueEntry : {id: crypto.randomUUID(), payload: item as TaskPayload}) : [];
}

async function writeQueue(items: QueueEntry[]): Promise<void> {
  await chrome.storage.session.set({ [SESSION_KEY]: items });
}

export async function enqueue(payload: TaskPayload): Promise<number> {
  return mutate(async () => {
    const queue = await readQueue();
    if (queue.length >= 100) { throw new Error(chrome.i18n.getMessage("queueFull")); }
    queue.push({id: crypto.randomUUID(), payload});
    await writeQueue(queue);
    return queue.length;
  });
}

export async function flush<T>(
  sendFn: (payload: TaskPayload) => Promise<T>,
): Promise<T[]> {
  if (inFlight) { return inFlight as Promise<T[]>; }
  const operation = (async () => {
    const queue = await mutate(async () => {
      const snapshot = await readQueue();
      await writeQueue(snapshot); // Persist IDs when migrating older session queues.
      return snapshot;
    });
    const results: T[] = [];
    for (const entry of queue) {
      try {
        const result = await sendFn(entry.payload);
        results.push(result);
        if (result && typeof result === "object" && "ok" in result && result.ok === false) { continue; }
        await mutate(async () => {
          const current = await readQueue();
          await writeQueue(current.filter(item => item.id !== entry.id));
        });
      } catch {
        // Keep this entry for a later retry; concurrent enqueues are never overwritten.
      }
    }
    return results;
  })();
  inFlight = operation;
  try { return await operation; } finally { inFlight = null; }
}

export async function pendingCount(): Promise<number> {
  return mutate(async () => (await readQueue()).length);
}
