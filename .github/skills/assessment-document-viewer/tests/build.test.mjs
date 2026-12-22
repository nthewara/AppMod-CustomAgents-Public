import test from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { mkdtemp, mkdir, writeFile, readFile, readdir, rm, symlink } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const builder = fileURLToPath(new URL('../scripts/build.mjs', import.meta.url));
const run = (...args) => spawnSync(process.execPath, [builder, ...args], { encoding: 'utf8' });

test('CLI exposes only single-file output and rejects unknown or missing arguments', () => {
  const help = run('--help');
  assert.equal(help.status, 0);
  assert.match(help.stdout, /ONLY one standalone HTML/);
  assert.doesNotMatch(help.stdout, /scaffold|--serve/);
  assert.match(run('--unsafe', 'true').stderr, /Invalid argument/);
  assert.match(run('--source').stderr, /Invalid argument/);
});

test('Rejects unsafe outputs before writing or installing anything, and preserves unrelated files', async () => {
  const temporary = await mkdtemp(path.join(tmpdir(), 'viewer-single-guards-'));
  try {
    const source = path.join(temporary, 'source documents');
    await mkdir(source);
    await writeFile(path.join(source, 'note.md'), '# Evidence\n');
    assert.match(run('--source', source, '--output', path.join(source, 'viewer.html')).stderr, /outside the read-only source tree/);
    assert.match(run('--source', source, '--output', path.join(temporary, 'viewer')).stderr, /single \.html file/);
    assert.match(run('--source', path.parse(temporary).root, '--output', path.join(temporary, 'viewer.html')).stderr, /outside the read-only source tree/);
    assert.notEqual(run('--source', path.join(temporary, 'missing'), '--output', path.join(temporary, 'viewer.html')).status, 0);
    const unrelated = path.join(temporary, 'existing.html');
    await writeFile(unrelated, '<h1>User document, not a generated library</h1>');
    assert.match(run('--source', source, '--output', unrelated).stderr, /unrelated file/);
    assert.equal(await readFile(unrelated, 'utf8'), '<h1>User document, not a generated library</h1>');
    const directoryOutput = path.join(temporary, 'directory.html');
    await mkdir(directoryOutput);
    assert.match(run('--source', source, '--output', directoryOutput).stderr, /directory or symlink/);
    assert.deepEqual(await readdir(source), ['note.md']);
    assert.equal(await readFile(path.join(source, 'note.md'), 'utf8'), '# Evidence\n');
  } finally {
    await rm(temporary, { recursive: true });
  }
});

test('Rejects a symlink output when the host permits creating symlinks', async (t) => {
  const temporary = await mkdtemp(path.join(tmpdir(), 'viewer-single-output-link-'));
  try {
    const source = path.join(temporary, 'source');
    await mkdir(source);
    const target = path.join(temporary, 'existing.html');
    await writeFile(target, '<h1>Unrelated file</h1>');
    const linkedOutput = path.join(temporary, 'linked.html');
    try {
      await symlink(target, linkedOutput);
    } catch (error) {
      if (['EPERM', 'EACCES', 'ENOTSUP', 'EOPNOTSUPP'].includes(error.code)) {
        t.skip(`Host does not permit symlink creation (${error.code})`);
        return;
      }
      throw error;
    }
    assert.match(run('--source', source, '--output', linkedOutput).stderr, /symlink/);
    assert.equal(await readFile(target, 'utf8'), '<h1>Unrelated file</h1>');
  } finally {
    await rm(temporary, { recursive: true });
  }
});

test('Rejects source paths redirected by a symlink when the host permits creating symlinks', async (t) => {
  const temporary = await mkdtemp(path.join(tmpdir(), 'viewer-single-source-link-'));
  try {
    const source = path.join(temporary, 'source');
    await mkdir(source);
    const redirected = path.join(temporary, 'redirected');
    try {
      await symlink(source, redirected);
    } catch (error) {
      if (['EPERM', 'EACCES', 'ENOTSUP', 'EOPNOTSUPP'].includes(error.code)) {
        t.skip(`Host does not permit symlink creation (${error.code})`);
        return;
      }
      throw error;
    }
    assert.match(run('--source', source, '--output', path.join(redirected, 'viewer.html')).stderr,
      /outside the read-only source tree/);
  } finally {
    await rm(temporary, { recursive: true });
  }
});
