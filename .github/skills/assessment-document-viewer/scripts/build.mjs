import { createHash, randomUUID } from 'node:crypto';
import { spawnSync } from 'node:child_process';
import { copyFile, mkdir, readdir, realpath, lstat, writeFile, readFile, mkdtemp, rm, unlink, rename } from 'node:fs/promises';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const digest = (buffer) => createHash('sha256').update(buffer).digest('hex');
const contains = (parent, child) => parent === child || child.startsWith(parent.endsWith(path.sep) ? parent : parent + path.sep);

async function prospectivePath(target) {
  try {
    return await realpath(target);
  } catch (error) {
    if (error.code !== 'ENOENT') throw error;
    const parent = path.dirname(target);
    if (parent === target) throw error;
    return path.join(await prospectivePath(parent), path.basename(target));
  }
}

async function existingOutput(file) {
  try {
    const info = await lstat(file);
    if (info.isSymbolicLink() || !info.isFile()) throw new Error(`Output must be an HTML file, not a directory or symlink: ${file}`);
    const bytes = await readFile(file);
    const html = bytes.toString('utf8');
    if (!html.includes('id="assessment-data"') || !html.includes('window.ASSESSMENT_ASSETS = bundle.assets;')) {
      throw new Error(`Refusing to overwrite an unrelated file: ${file}. Choose a new output filename.`);
    }
    return digest(bytes);
  } catch (error) {
    if (error.code === 'ENOENT') return null;
    throw error;
  }
}

async function snapshot(directory, prefix = '') {
  const hashes = {};
  const entries = await readdir(directory, { withFileTypes: true });
  for (const entry of entries.sort((a, b) => a.name.localeCompare(b.name))) {
    const relative = prefix + entry.name;
    if (entry.isDirectory()) Object.assign(hashes, await snapshot(path.join(directory, entry.name), relative + '/'));
    else if (entry.isFile()) hashes[relative] = digest(await readFile(path.join(directory, entry.name)));
    else throw new Error(`Unsupported symbolic link or special source file: ${relative}`);
  }
  return hashes;
}

async function copyTemplate(from, to) {
  await mkdir(to, { recursive: true });
  for (const entry of await readdir(from, { withFileTypes: true })) {
    if (entry.isDirectory()) await copyTemplate(path.join(from, entry.name), path.join(to, entry.name));
    else if (entry.isFile()) await copyFile(path.join(from, entry.name), path.join(to, entry.name));
    else throw new Error(`Unexpected template entry: ${entry.name}`);
  }
}

function run(args, cwd) {
  const npm = process.platform === 'win32' ? 'npm.cmd' : 'npm';
  const result = spawnSync(npm, args, { cwd, stdio: 'inherit', shell: process.platform === 'win32' });
  if (result.error) throw result.error;
  if (result.status !== 0) throw new Error(`npm ${args.join(' ')} failed (${result.signal || `exit ${result.status}`}). No HTML was published.`);
}

async function main() {
  const options = {
    source: './Assessments', output: './assessments-viewer/assessments-standalone.html',
    title: 'Assessment Library', workspace: path.basename(process.cwd())
  };
  let installBrowser = false;
  const args = process.argv.slice(2);
  if (args.length === 1 && args[0] === '--help') {
    console.log('Usage: node build.mjs [--source folder] [--output file.html] [--title label] [--workspace label] [--install-browser]\nBuilds and verifies in temporary storage, then publishes ONLY one standalone HTML. Existing generated exports can be refreshed; unrelated files are never overwritten.');
    return;
  }
  for (let index = 0; index < args.length; index++) {
    if (args[index] === '--install-browser') { installBrowser = true; continue; }
    const key = args[index].slice(2);
    if (!args[index].startsWith('--') || !Object.hasOwn(options, key) ||
        !args[index + 1]?.trim() || args[index + 1].startsWith('--')) {
      throw new Error(`Invalid argument: ${args[index]}. Run with --help for usage.`);
    }
    options[key] = args[++index].trim();
  }
  const source = await realpath(path.resolve(options.source));
  if (!(await lstat(source)).isDirectory()) throw new Error(`Source is not a directory: ${source}`);
  const requestedOutput = path.resolve(options.output);
  if (path.extname(requestedOutput).toLowerCase() !== '.html') throw new Error('Output must name a single .html file, not a viewer folder.');
  const initialOutput = await existingOutput(requestedOutput);
  const output = await prospectivePath(requestedOutput);
  if (contains(source, output)) throw new Error('Output must be outside the read-only source tree.');
  const initialSource = await snapshot(source);
  const temporary = await mkdtemp(path.join(tmpdir(), 'assessment-viewer-build-'));
  let staged;
  try {
    const work = path.join(temporary, 'builder');
    await copyTemplate(fileURLToPath(new URL('../assets/viewer/', import.meta.url)), work);
    await writeFile(path.join(work, 'viewer.config.json'), JSON.stringify({
      source, title: options.title, workspace: options.workspace
    }, null, 2) + '\n');
    console.log(`Building locally in temporary storage: ${temporary}`);
    run(['ci', '--no-fund', '--no-audit'], work);
    if (installBrowser) run(['run', 'browser:install'], work);
    run(['run', 'build'], work);
    run(['test'], work);
    run(['run', 'test:browser'], work);
    if (JSON.stringify(await snapshot(source)) !== JSON.stringify(initialSource)) {
      throw new Error('Source paths or bytes changed during the build. No HTML was published; retry against a stable source folder.');
    }
    if (await prospectivePath(requestedOutput) !== output || await existingOutput(requestedOutput) !== initialOutput) {
      throw new Error('Output changed during the build. Refusing to overwrite concurrent work.');
    }
    const bytes = await readFile(path.join(work, 'assessments-standalone.html'));
    await mkdir(path.dirname(output), { recursive: true });
    staged = path.join(path.dirname(output), `.${path.basename(output)}.${randomUUID()}.tmp`);
    await writeFile(staged, bytes, { flag: 'wx' });
    await rename(staged, output);
    staged = undefined;
    console.log(`Published single HTML: ${output}\n${(bytes.length / 1048576).toFixed(1)} MB. Source unchanged. No supporting files required.`);
  } finally {
    try {
      if (staged) await unlink(staged);
    } finally {
      await rm(temporary, { recursive: true });
    }
  }
}

try {
  await main();
} catch (error) {
  console.error(`Assessment viewer build failed: ${error.message}`);
  process.exitCode = 1;
}
