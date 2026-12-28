import type { Server } from "node:http";
import { app } from "./app.js";
import { connectDatabase, disconnectDatabase } from "./config/database.js";
import { env } from "./config/env.js";
import { logger } from "./config/logger.js";
import { startMqttWorker, stopMqttWorker } from "./integrations/mqtt/mqtt-worker.service.js";

const SHUTDOWN_TIMEOUT_MS = 10_000;

let server: Server | undefined;
let isShuttingDown = false;

async function shutdown(signal: string, exitCode = 0): Promise<void> {
  if (isShuttingDown) {
    return;
  }
  isShuttingDown = true;

  logger.info({ signal }, "Shutdown signal received; closing HTTP server and database connections");

  const forceExitTimer = setTimeout(() => {
    logger.error("Graceful shutdown timed out; forcing exit");
    process.exit(1);
  }, SHUTDOWN_TIMEOUT_MS);
  forceExitTimer.unref();

  try {
    if (server) {
      await new Promise<void>((resolve, reject) => {
        server?.close((err) => {
          if (err) {
            reject(err);
            return;
          }
          resolve();
        });
      });
      logger.info("HTTP server closed");
    }

    await stopMqttWorker();
    await disconnectDatabase();
    clearTimeout(forceExitTimer);
    process.exit(exitCode);
  } catch (error) {
    logger.error({ err: error }, "Error during graceful shutdown");
    clearTimeout(forceExitTimer);
    process.exit(1);
  }
}

async function startServer(): Promise<void> {
  await connectDatabase();
  await startMqttWorker();

  server = app.listen(env.PORT, () => {
    logger.info(
      {
        port: env.PORT,
        nodeEnv: env.NODE_ENV,
        apiPrefix: env.API_PREFIX,
        docsEnabled: !env.isProduction,
      },
      "Smart Crop Health backend server is listening",
    );
  });

  server.on("error", (error) => {
    logger.fatal({ err: error }, "HTTP server failed to start");
    void shutdown("SERVER_ERROR", 1);
  });
}

process.on("SIGINT", () => {
  void shutdown("SIGINT", 0);
});

process.on("SIGTERM", () => {
  void shutdown("SIGTERM", 0);
});

process.on("unhandledRejection", (reason) => {
  logger.fatal({ err: reason }, "Unhandled promise rejection");
  void shutdown("UNHANDLED_REJECTION", 1);
});

process.on("uncaughtException", (error) => {
  logger.fatal({ err: error }, "Uncaught exception");
  void shutdown("UNCAUGHT_EXCEPTION", 1);
});

startServer().catch((error: unknown) => {
  logger.fatal({ err: error }, "Fatal error during server startup");
  process.exit(1);
});
