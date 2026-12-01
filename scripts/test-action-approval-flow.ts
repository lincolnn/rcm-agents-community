// Offline smoke test for the dashboard review flow.
import assert from "node:assert/strict";
import { dispatchAction } from "../server/shared/actions/index.ts";
import { approveAction, getActionById } from "../server/shared/actions/confirmationGate.ts";

const io = { emit() {} } as unknown as Parameters<typeof dispatchAction>[3];
const proposal = await dispatchAction("draft_document", "Review sample letter", {
  title: "Synthetic appeal", body: "Fictional denial for offline testing."
}, io, "test");
assert.equal(proposal.status, "pending");
assert.equal(getActionById(proposal.action_id)?.status, "pending");
assert.ok(approveAction(proposal.action_id, undefined, io).success);
assert.equal(getActionById(proposal.action_id), undefined);
console.log("Draft proposed and approved.");
