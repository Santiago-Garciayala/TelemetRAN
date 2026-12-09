FROM maven:3.9-amazoncorretto-25 AS build
WORKDIR /telemetran
COPY pom.xml .
RUN mvn dependency:go-offline
COPY src ./src
RUN mvn clean package -DskipTests

FROM amazoncorretto:25-alpine
WORKDIR /telemetran
COPY --from=build /telemetran/target/*.jar telemetran.jar

EXPOSE 21746
ENTRYPOINT ["java", "-jar", "telemetran.jar"]
