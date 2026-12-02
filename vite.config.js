import { resolve } from 'node:path'
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

export default defineConfig({
  plugins: [react(), tailwindcss()],
  // six pages: home, About, the Craftsmanship gallery, Dentist Partnership, Consultation and Insights,
  // plus the article page that shows one Insights post, the privacy policy, the terms and the WMDA video library (Watch)
  build: {
    rollupOptions: {
      input: {
        main: resolve(import.meta.dirname, 'index.html'),
        craftsmanship: resolve(import.meta.dirname, 'craftsmanship.html'),
        partnership: resolve(import.meta.dirname, 'partnership.html'),
        consultation: resolve(import.meta.dirname, 'consultation.html'),
        about: resolve(import.meta.dirname, 'about.html'),
        insights: resolve(import.meta.dirname, 'insights.html'),
        article: resolve(import.meta.dirname, 'article.html'),
        privacy: resolve(import.meta.dirname, 'privacy.html'),
        terms: resolve(import.meta.dirname, 'terms.html'),
        watch: resolve(import.meta.dirname, 'watch.html'),
      },
    },
  },
})
