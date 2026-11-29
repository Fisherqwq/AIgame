'use strict';

let engine = null;
let startup = null;
let pending = null;
let activeId = 0;
let bestScore = null;
let ready = false;
let failed = false;
let readyTimer = 0;

function postError(id, message) {
  self.postMessage({ type: 'error', id, message });
}

function startEngine() {
  if (startup) return startup;
  startup = new Promise((resolve, reject) => {
    try {
      const engineUrl = new URL('vendor/stockfish-17.1-lite-single-03e3232.js', self.location.href);
      engine = new Worker(engineUrl.href);
      engine.addEventListener('message', event => {
        const line = String(event.data || '').trim();
        if (line === 'uciok') {
          engine.postMessage('setoption name Threads value 1');
          engine.postMessage('isready');
          return;
        }
        if (line === 'readyok') {
          ready = true;
          self.clearTimeout(readyTimer);
          resolve();
          runPending();
          return;
        }
        if (!line.startsWith('info ')) {
          if (line.startsWith('bestmove')) finishSearch();
          return;
        }
        if (!activeId) return;
        const mate = line.match(/\bscore mate (-?\d+)/);
        const cp = line.match(/\bscore cp (-?\d+)/);
        if (mate) bestScore = { mate: Number(mate[1]) };
        else if (cp) bestScore = { cp: Number(cp[1]) };
      });
      engine.addEventListener('error', event => {
        failed = true;
        const id = pending ? pending.id : activeId;
        postError(id, event.message || 'Stockfish worker failed');
        reject(new Error(event.message || 'Stockfish worker failed'));
      });
      readyTimer = self.setTimeout(() => reject(new Error('Stockfish worker initialization timed out')), 20000);
      engine.postMessage('uci');
    } catch (error) {
      failed = true;
      reject(error);
    }
  });
  return startup;
}

function runPending() {
  if (!ready || !pending || failed || activeId) return;
  const job = pending;
  pending = null;
  activeId = job.id;
  bestScore = null;
  engine.postMessage(`position fen ${job.fen}`);
  engine.postMessage(`go depth ${job.depth}`);
}

function finishSearch() {
  if (!activeId) return;
  const id = activeId;
  activeId = 0;
  if (!bestScore) postError(id, 'No Stockfish score was returned');
  else self.postMessage({ type: 'evaluation', id, ...bestScore });
  runPending();
}

self.addEventListener('message', async event => {
  const data = event.data || {};
  if (data.type !== 'analyze') return;
  const id = Number(data.id) || 0;
  const fen = String(data.fen || '').trim();
  if (!id || !/^[1-8pnbrqkPNBRQK/]+\s+[wb]\s+/.test(fen)) {
    postError(id, 'Invalid FEN');
    return;
  }
  pending = { id, fen, depth: Math.min(18, Math.max(8, Number(data.depth) || 14)) };
  if (activeId && engine) engine.postMessage('stop');
  if (failed) { postError(id, 'Stockfish worker is unavailable'); return; }
  try { await startEngine(); runPending(); }
  catch (error) { failed = true; postError(id, error && error.message ? error.message : 'Stockfish worker failed'); }
});
