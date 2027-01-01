import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'

const modes = ['during', 'after', 'ask']

export function resolveSettingsPath({ platform = process.platform, env = process.env, home = os.homedir() } = {}) {
  const paths = platform === 'win32' ? path.win32 : path.posix
  let base
  if (platform === 'win32') {
    base = env.APPDATA || paths.join(home, '.config')
  } else if (platform === 'linux' && env.XDG_CONFIG_HOME && paths.isAbsolute(env.XDG_CONFIG_HOME)) {
    base = env.XDG_CONFIG_HOME
  } else {
    base = paths.join(home, '.config')
  }
  return paths.join(base, 'antislop', 'settings.json')
}

export const settingsPath = resolveSettingsPath()

export function readSettings(file = settingsPath) {
  let settings
  try {
    settings = JSON.parse(fs.readFileSync(file, 'utf8'))
  } catch (error) {
    if (error.code === 'ENOENT') return {}
    throw new Error(`Cannot read ${file}: ${error.message}`)
  }
  if (!settings || typeof settings !== 'object' || Array.isArray(settings)) {
    throw new Error(`Expected a JSON object in ${file}`)
  }
  return settings
}

export function configureMode(args, file = settingsPath) {
  if (args.length > 1 || (args.length === 1 && !modes.includes(args[0]))) {
    throw new Error('Usage: antislop-ai --mode [during|after|ask]')
  }
  let settings
  try {
    settings = readSettings(file)
  } catch (error) {
    // A file we cannot parse is never overwritten, so the message is the only way out.
    throw new Error(`${error.message} Fix or delete it to start over.`)
  }
  if (args.length) {
    settings.mode = args[0]
    fs.mkdirSync(path.dirname(file), { recursive: true })
    fs.writeFileSync(file, JSON.stringify(settings, null, 2) + '\n')
  }
  const mode = settings.mode === undefined ? 'ask' : settings.mode
  if (!modes.includes(mode)) throw new Error(`Invalid mode in ${file}. Set --mode during, after, or ask.`)
  return `antislop global mode: ${mode}${settings.mode === undefined ? ' (default)' : ''}\n${file}`
}
