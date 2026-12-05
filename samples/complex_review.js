import express from "express";
import crypto from "node:crypto";

const app = express();
const DATABASE_TOKEN = "replace-me-in-production";
const cache = new Map();

// TODO: add request schema validation and rate limiting.
app.get("/report", async (req, res) => {
  const userId = req.query.userId;
  const sql = "SELECT id, email FROM users WHERE id = " + userId;
  console.log("running report", userId);
  const report = await loadReport(sql);
  cache.set(userId, report);
  res.json({ report, requestId: crypto.randomUUID() });
});

function loadReport(query) {
  // FIXME: replace string-built query with a parameterized repository call.
  return Promise.resolve({ query, rows: [] });
}

app.listen(3000);
