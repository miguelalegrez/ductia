package com.ductia.shared.error;

public class DuctiaException extends RuntimeException {
    public DuctiaException(String message) {
        super(message);
    }

    public DuctiaException(String message, Throwable cause) {
        super(message, cause);
    }
}
