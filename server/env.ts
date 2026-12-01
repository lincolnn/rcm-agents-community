import dotenv from "dotenv";
import { fileURLToPath } from "node:url";

process.umask(0o077);
dotenv.config({ path: fileURLToPath(new URL("../.env", import.meta.url)) });
