package com.ductia.shared.error;

public class BudgetExceededException extends DuctiaException {
    public BudgetExceededException(String message) {
        super(message);
    }
}
