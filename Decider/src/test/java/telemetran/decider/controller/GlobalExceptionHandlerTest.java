package telemetran.decider.controller;

import jakarta.persistence.EntityExistsException;
import org.junit.jupiter.api.Test;
import org.springframework.dao.DataIntegrityViolationException;
import org.springframework.http.HttpStatus;
import org.springframework.http.ProblemDetail;
import org.springframework.http.converter.HttpMessageNotReadableException;

import java.sql.SQLException;

import static org.assertj.core.api.Assertions.assertThat;

class GlobalExceptionHandlerTest {

    private final GlobalExceptionHandler handler = new GlobalExceptionHandler();

    @Test
    void handleDataIntegrityViolation_returnsConflictForPostgresUniqueViolation() {
        SQLException sqlEx = new SQLException("duplicate key value violates unique constraint", "23505");
        DataIntegrityViolationException ex = new DataIntegrityViolationException("duplicate", sqlEx);

        ProblemDetail problem = handler.handleDataIntegrityViolation(ex);

        assertThat(problem.getStatus()).isEqualTo(HttpStatus.CONFLICT.value());
        assertThat(problem.getTitle()).isEqualTo("Duplicate Telemetry Record");
    }

    @Test
    void handleDataIntegrityViolation_returnsBadRequestForOtherConstraintViolations() {
        SQLException sqlEx = new SQLException("null value in column violates not-null constraint", "23502");
        DataIntegrityViolationException ex = new DataIntegrityViolationException("not null", sqlEx);

        ProblemDetail problem = handler.handleDataIntegrityViolation(ex);

        assertThat(problem.getStatus()).isEqualTo(HttpStatus.BAD_REQUEST.value());
        assertThat(problem.getTitle()).isEqualTo("Data Integrity Violation");
    }

    @Test
    void handleEntityExists_returnsConflict() {
        ProblemDetail problem = handler.handleEntityExists(new EntityExistsException("already exists"));

        assertThat(problem.getStatus()).isEqualTo(HttpStatus.CONFLICT.value());
        assertThat(problem.getTitle()).isEqualTo("Duplicate Telemetry Record");
    }

    @Test
    void handleUnreadableMessage_returnsBadRequest() {
        ProblemDetail problem = handler.handleUnreadableMessage(
                new HttpMessageNotReadableException("bad json", (org.springframework.http.HttpInputMessage) null)
        );

        assertThat(problem.getStatus()).isEqualTo(HttpStatus.BAD_REQUEST.value());
        assertThat(problem.getTitle()).isEqualTo("Malformed Request");
    }
}
