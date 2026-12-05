# syntax=docker/dockerfile:1
FROM maven:3.9.11-eclipse-temurin-17 AS build
WORKDIR /build
ARG MAVEN_PROFILE=vulnerable-demo

# Resolve dependencies before copying the frequently changing source files.
COPY pom.xml ./
RUN --mount=type=cache,target=/root/.m2 \
    mvn --batch-mode --no-transfer-progress -P"$MAVEN_PROFILE" dependency:go-offline
COPY src ./src
RUN --mount=type=cache,target=/root/.m2 \
    mvn --batch-mode --no-transfer-progress -DskipTests=false -P"$MAVEN_PROFILE" clean package \
    org.apache.maven.plugins:maven-dependency-plugin:3.9.0:copy-dependencies \
    -DincludeScope=runtime && mkdir -p target/dependency

FROM eclipse-temurin:17-jre-jammy AS runtime
LABEL org.opencontainers.image.source="https://github.com/AdemolaBTheG/ci-cd-uebung-Bello"
WORKDIR /app
COPY --from=build --chown=10001:10001 /build/target/ci-cd-uebung-1.0.0.jar /app/app.jar
COPY --from=build --chown=10001:10001 /build/target/dependency/ /app/lib/
USER 10001:10001
ENTRYPOINT ["java", "-cp", "/app/app.jar:/app/lib/*", "com.example.cicd.App"]
