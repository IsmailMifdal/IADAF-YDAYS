# Le cache /root/.m2 est partagé entre builds (BuildKit) : les dépendances
# ne sont téléchargées qu'une fois, et -U + les retentatives absorbent les
# erreurs passagères de Maven Central (502, coupures) qui faisaient échouer
# toute la stack.
FROM maven:3.9-eclipse-temurin-17-alpine AS build
WORKDIR /build

# POM parent, module de sécurité partagé et service
COPY pom.xml .
COPY iadaf-security/pom.xml iadaf-security/
COPY iadaf-security/src iadaf-security/src
COPY analytics-service/pom.xml analytics-service/
COPY analytics-service/src analytics-service/src

# Une seule étape : le cache /root/.m2 n'est pas restauré avec les couches
# (CI, nettoyage BuildKit) et peut contenir le module d'une autre branche.
RUN --mount=type=cache,target=/root/.m2,sharing=locked \
    mvn -B -q -U -Daether.connector.http.retryHandler.count=5 install -N \
 && mvn -B -q -U -Daether.connector.http.retryHandler.count=5 -f iadaf-security/pom.xml install -DskipTests \
 && mvn -B -q -U -Daether.connector.http.retryHandler.count=5 -f analytics-service/pom.xml package -DskipTests

# --- Runtime ---
FROM eclipse-temurin:17-jre-alpine
WORKDIR /app
COPY --from=build /build/analytics-service/target/*.jar app.jar
# Alpine security fixes published since the base image; curl for the
# healthcheck; an unprivileged user to run the service.
RUN apk upgrade --no-cache \
 && apk add --no-cache curl \
 && addgroup -S app && adduser -S -G app app
USER app
EXPOSE 8085
ENTRYPOINT ["java", "-jar", "app.jar"]
