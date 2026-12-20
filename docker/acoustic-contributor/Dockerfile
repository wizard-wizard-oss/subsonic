FROM node:22-bookworm-slim
WORKDIR /app/web-pc
COPY src/web-pc/static/acoustic ./static/acoustic
COPY src/web-pc/acoustic-contributor ./acoustic-contributor
USER node
CMD ["node", "acoustic-contributor/contributor.js"]
