// Uso: node grabar.js 03 [05 ...]   (graba los videos indicados; sin argumentos, todos)
const fs = require('fs'), path = require('path'); const { grabar } = require('./rec.js');
(async () => { const ids = process.argv.slice(2); const todos = fs.readdirSync(path.join(__dirname, 'v')).filter(f => f.endsWith('.js')).sort();
  for (const f of todos) { if (ids.length && !ids.some(i => f.startsWith(i))) continue; console.log('>>', f); await grabar(require('./v/' + f)); } })().catch(e => { console.error(e); process.exit(1); });
