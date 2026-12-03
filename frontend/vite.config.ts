import { defineConfig, loadEnv } from "vite";
import type { ConfigEnv, Plugin, ViteDevServer } from "vite";
import { tanstackRouter } from "@tanstack/router-plugin/vite";

const PORT = 4004;

const allowedHosts = (raw: string): string[] =>
    raw
        .split(",")
        .map((h) => h.trim())
        .filter(Boolean);

const canonicalUrlBanner = (host: string): Plugin => ({
    name: "talent:canonical-url-banner",
    configureServer(server: ViteDevServer) {
        const printUrls = server.printUrls.bind(server);
        server.printUrls = () => {
            printUrls();
            if (host) {
                server.config.logger.info(`  >  All devices (phone / tablet / PC):  http://${host}:${PORT}/`);
            }
        };
    },
});

export default ({ mode }: ConfigEnv) => {
    const env = loadEnv(mode, process.cwd(), "");
    const hosts = allowedHosts(env.VITE_ALLOWED_HOSTS || "talent_dev");

    return defineConfig({
        plugins: [
            tanstackRouter({
                target: "react",
                autoCodeSplitting: true,
            }),
            canonicalUrlBanner(hosts[0]),
        ],
        server: {
            port: PORT,
            host: "0.0.0.0",
            allowedHosts: hosts,
            proxy: {
                "/api": {
                    target: env.VITE_PROXY_TARGET || "http://127.0.0.1:8004",
                    changeOrigin: true,
                    secure: false,
                    autoRewrite: true,
                },
            },
        },
    });
};
