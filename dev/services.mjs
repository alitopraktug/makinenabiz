// Docker olmadan geliştirme için PostgreSQL ve MQTT. Yalnızca bu bilgisayardan erişilir.
import { existsSync } from 'node:fs';
import { createServer } from 'node:net';
import { fileURLToPath } from 'node:url';
import { Aedes } from 'aedes';
import EmbeddedPostgres from 'embedded-postgres';

const databaseDir = fileURLToPath(new URL('./.data/pg', import.meta.url));
const pg = new EmbeddedPostgres({
  databaseDir, user: 'makinenabiz', password: 'local-only', port: 55432, persistent: true,
  initdbFlags: ['--locale=C', '--encoding=UTF8'],
  postgresFlags: ['-c', 'listen_addresses=127.0.0.1'],
  onLog: () => {}, onError: (e) => { if (e) console.error(String(e)); }
});
const fresh = !existsSync(`${databaseDir}/PG_VERSION`);
if (fresh) await pg.initialise();
await pg.start();
if (fresh) for (const name of ['makinenabiz', 'makinenabiz_test']) await pg.createDatabase(name);

const broker = await Aedes.createBroker();
const server = createServer(broker.handle);
server.listen(1883, '127.0.0.1', () => console.log('HAZIR: PostgreSQL 55432, MQTT 1883'));

async function stop() {
  server.close();
  broker.close();
  await pg.stop();
  process.exit(0);
}
process.on('SIGINT', stop);
process.on('SIGTERM', stop);
