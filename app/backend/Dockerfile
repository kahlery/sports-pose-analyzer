# Carve backend API — multi-stage build producing a small static binary.
# Build context = app/backend.
FROM golang:1.24-alpine AS build
WORKDIR /src
COPY go.mod go.sum ./
RUN go mod download
COPY . .
RUN CGO_ENABLED=0 GOOS=linux go build -ldflags="-s -w" -o /out/backend .

FROM alpine:3.20
RUN apk add --no-cache ca-certificates
WORKDIR /app
COPY --from=build /out/backend /app/backend
ENV MEDIA_DIR=/media PORT=8080
EXPOSE 8080
ENTRYPOINT ["/app/backend"]
