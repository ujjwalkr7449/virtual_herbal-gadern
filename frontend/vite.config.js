import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

const legacyPages = new Set([
  '/homeresponsive.html', '/rough_code.html', '/madicineplants.html', '/homeramidies.html',
  '/ayurveda.html', '/yoga.html', '/unani.html', '/siddha.html', '/homeopathy.html',
  '/3DMODELS.html', '/vrtour.html', '/Herbal_Supplements.html', '/product.html',
  '/des_Ahwagandha.html', '/des_Aloevara.html', '/des_Turmeric.html', '/des_Hatha_Yoga.html',
  '/description_page.html', '/description_page%20copy.html', '/remedies.html',
  '/joinNow.html', '/login.html', '/ilaj-bil-dawa.html', '/ilaj-bil-ghiza.html',
  '/ilaj-bil-tadbeer.html', '/jarahat.html'
]);

export default defineConfig({
  plugins: [react(), {
    name: 'legacy-page-spa-routing',
    configureServer(server) {
      server.middlewares.use((req, _res, next) => {
        const pathname = (req.url || '').split('?')[0];
        if (legacyPages.has(pathname)) req.url = `/index.html${(req.url || '').slice(pathname.length)}`;
        next();
      });
    }
  }],
  server: { host: '0.0.0.0', proxy: { '/api': { target: 'http://127.0.0.1:8000', changeOrigin: true }, '/media': { target: 'http://127.0.0.1:8000', changeOrigin: true } } },
  build: { outDir: 'dist', emptyOutDir: true }
});
