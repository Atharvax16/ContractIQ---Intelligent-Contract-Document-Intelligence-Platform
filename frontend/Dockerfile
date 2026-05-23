FROM node:20-alpine

WORKDIR /app

# Install dependencies (cached layer)
COPY package.json package-lock.json* ./
RUN npm install

# Application source
COPY . .

EXPOSE 3000

CMD ["npm", "run", "dev"]
