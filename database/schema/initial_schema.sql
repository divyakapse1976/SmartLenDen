BEGIN;

CREATE TABLE alembic_version (
    version_num VARCHAR(32) NOT NULL, 
    CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num)
);

-- Running upgrade  -> 7c819f34798c

CREATE TABLE users (
    id UUID NOT NULL, 
    full_name VARCHAR(150) NOT NULL, 
    email VARCHAR(255), 
    password_hash VARCHAR(255), 
    google_id VARCHAR(255), 
    account_type VARCHAR(20) DEFAULT 'personal' NOT NULL, 
    theme VARCHAR(20) DEFAULT 'system' NOT NULL, 
    is_active BOOLEAN DEFAULT 'true' NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    PRIMARY KEY (id), 
    CONSTRAINT ck_users_account_type CHECK (account_type IN ('personal', 'demo')), 
    CONSTRAINT ck_users_theme CHECK (theme IN ('light', 'dark', 'system')), 
    UNIQUE (email), 
    UNIQUE (google_id)
);

CREATE TABLE categories (
    id UUID NOT NULL, 
    user_id UUID NOT NULL, 
    name VARCHAR(100) NOT NULL, 
    transaction_type VARCHAR(20) NOT NULL, 
    icon VARCHAR(100), 
    color VARCHAR(20), 
    PRIMARY KEY (id), 
    CONSTRAINT ck_categories_transaction_type CHECK (transaction_type IN ('income', 'expense')), 
    FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE, 
    CONSTRAINT uq_category_owner_type UNIQUE (id, user_id, transaction_type), 
    CONSTRAINT uq_user_category UNIQUE (user_id, name, transaction_type)
);

CREATE INDEX ix_categories_user_id ON categories (user_id);

CREATE TABLE chat_history (
    id UUID NOT NULL, 
    user_id UUID NOT NULL, 
    conversation_id UUID NOT NULL, 
    role VARCHAR(20) NOT NULL, 
    message TEXT NOT NULL, 
    response_data JSONB, 
    model_name VARCHAR(100), 
    is_bookmarked BOOLEAN DEFAULT 'false' NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    PRIMARY KEY (id), 
    CONSTRAINT ck_chat_history_role CHECK (role IN ('user', 'assistant')), 
    FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE INDEX ix_chat_history_conversation ON chat_history (user_id, conversation_id, created_at);

CREATE INDEX ix_chat_history_user_date ON chat_history (user_id, created_at);

CREATE TABLE expense_groups (
    id UUID NOT NULL, 
    created_by UUID, 
    name VARCHAR(150) NOT NULL, 
    description TEXT, 
    group_type VARCHAR(50), 
    is_archived BOOLEAN DEFAULT 'false' NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    PRIMARY KEY (id), 
    FOREIGN KEY(created_by) REFERENCES users (id) ON DELETE SET NULL
);

CREATE INDEX ix_expense_groups_creator ON expense_groups (created_by);

CREATE TABLE notifications (
    id UUID NOT NULL, 
    user_id UUID NOT NULL, 
    title VARCHAR(200) NOT NULL, 
    message TEXT NOT NULL, 
    notification_type VARCHAR(50) NOT NULL, 
    priority VARCHAR(20) DEFAULT 'normal' NOT NULL, 
    reference_type VARCHAR(50), 
    reference_id UUID, 
    action_url VARCHAR(255), 
    deduplication_key VARCHAR(255), 
    notification_data JSONB, 
    is_read BOOLEAN DEFAULT 'false' NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    read_at TIMESTAMP WITH TIME ZONE, 
    PRIMARY KEY (id), 
    CONSTRAINT ck_notifications_type CHECK (notification_type IN ('budget_alert', 'subscription_reminder', 'anomaly_alert', 'savings_goal', 'duplicate_transaction', 'group_expense', 'prediction_insight', 'financial_wrapped', 'system')), 
    CONSTRAINT ck_notifications_priority CHECK (priority IN ('low', 'normal', 'high')), 
    FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE, 
    CONSTRAINT uq_notification_deduplication UNIQUE (user_id, deduplication_key)
);

CREATE INDEX ix_notifications_user_date ON notifications (user_id, created_at);

CREATE INDEX ix_notifications_user_read ON notifications (user_id, is_read);

CREATE TABLE savings_goals (
    id UUID NOT NULL, 
    user_id UUID NOT NULL, 
    goal_name VARCHAR(150) NOT NULL, 
    description TEXT, 
    target_amount NUMERIC(14, 2) NOT NULL, 
    saved_amount NUMERIC(14, 2) DEFAULT '0.00' NOT NULL, 
    target_date DATE, 
    plant_type VARCHAR(30) DEFAULT 'sunflower' NOT NULL, 
    status VARCHAR(20) DEFAULT 'active' NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    PRIMARY KEY (id), 
    CONSTRAINT ck_savings_plant_type CHECK (plant_type IN ('sunflower', 'rose', 'tulip', 'lotus', 'tree')), 
    CONSTRAINT ck_savings_valid_status CHECK (status IN ('active', 'completed', 'paused', 'cancelled')), 
    CONSTRAINT ck_savings_nonnegative_amount CHECK (saved_amount >= 0), 
    CONSTRAINT ck_savings_positive_target CHECK (target_amount > 0), 
    FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE INDEX ix_savings_user_status ON savings_goals (user_id, status);

CREATE TABLE subscriptions (
    id UUID NOT NULL, 
    user_id UUID NOT NULL, 
    name VARCHAR(150) NOT NULL, 
    description TEXT, 
    amount NUMERIC(14, 2) NOT NULL, 
    billing_cycle VARCHAR(20) NOT NULL, 
    start_date DATE NOT NULL, 
    next_billing_date DATE NOT NULL, 
    reminder_days INTEGER DEFAULT '3' NOT NULL, 
    auto_renew BOOLEAN DEFAULT 'false' NOT NULL, 
    status VARCHAR(20) DEFAULT 'active' NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    PRIMARY KEY (id), 
    CONSTRAINT ck_subscriptions_billing_cycle CHECK (billing_cycle IN ('weekly', 'monthly', 'quarterly', 'half_yearly', 'yearly')), 
    CONSTRAINT ck_subscriptions_valid_status CHECK (status IN ('active', 'paused', 'cancelled')), 
    CONSTRAINT ck_subscriptions_positive_amount CHECK (amount > 0), 
    CONSTRAINT ck_subscriptions_valid_dates CHECK (next_billing_date >= start_date), 
    CONSTRAINT ck_subscriptions_reminder_days CHECK (reminder_days >= 0 AND reminder_days <= 30), 
    FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE INDEX ix_subscriptions_user_billing ON subscriptions (user_id, next_billing_date);

CREATE INDEX ix_subscriptions_user_status ON subscriptions (user_id, status);

CREATE TABLE budgets (
    id UUID NOT NULL, 
    user_id UUID NOT NULL, 
    category_id UUID NOT NULL, 
    transaction_type VARCHAR(20) DEFAULT 'expense' NOT NULL, 
    amount_limit NUMERIC(14, 2) NOT NULL, 
    start_date DATE NOT NULL, 
    end_date DATE NOT NULL, 
    alert_threshold NUMERIC(5, 2) DEFAULT '80.00' NOT NULL, 
    is_active BOOLEAN DEFAULT 'true' NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    PRIMARY KEY (id), 
    CONSTRAINT ck_budgets_expense_only CHECK (transaction_type = 'expense'), 
    CONSTRAINT ck_budgets_alert_threshold CHECK (alert_threshold > 0 AND alert_threshold <= 100), 
    CONSTRAINT ck_budgets_positive_limit CHECK (amount_limit > 0), 
    CONSTRAINT ck_budgets_valid_dates CHECK (end_date >= start_date), 
    CONSTRAINT fk_budget_category_owner_type FOREIGN KEY(category_id, user_id, transaction_type) REFERENCES categories (id, user_id, transaction_type), 
    FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE, 
    CONSTRAINT uq_budget_category_period UNIQUE (user_id, category_id, start_date, end_date)
);

CREATE INDEX ix_budgets_user_period ON budgets (user_id, start_date, end_date);

CREATE TABLE group_members (
    id UUID NOT NULL, 
    group_id UUID NOT NULL, 
    user_id UUID, 
    display_name VARCHAR(150) NOT NULL, 
    role VARCHAR(20) DEFAULT 'member' NOT NULL, 
    is_active BOOLEAN DEFAULT 'true' NOT NULL, 
    joined_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    PRIMARY KEY (id), 
    CONSTRAINT ck_group_members_role CHECK (role IN ('admin', 'member')), 
    FOREIGN KEY(group_id) REFERENCES expense_groups (id) ON DELETE CASCADE, 
    FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE SET NULL, 
    CONSTRAINT uq_group_registered_member UNIQUE (group_id, user_id), 
    CONSTRAINT uq_group_member_identity UNIQUE (id, group_id)
);

CREATE INDEX ix_group_members_group_id ON group_members (group_id);

CREATE INDEX ix_group_members_user_id ON group_members (user_id);

CREATE TABLE predictions (
    id UUID NOT NULL, 
    user_id UUID NOT NULL, 
    category_id UUID, 
    transaction_type VARCHAR(20) DEFAULT 'expense' NOT NULL, 
    prediction_type VARCHAR(30) NOT NULL, 
    predicted_amount NUMERIC(14, 2) NOT NULL, 
    lower_bound NUMERIC(14, 2), 
    upper_bound NUMERIC(14, 2), 
    period_start DATE NOT NULL, 
    period_end DATE NOT NULL, 
    model_name VARCHAR(100) NOT NULL, 
    model_version VARCHAR(50) NOT NULL, 
    training_records INTEGER NOT NULL, 
    model_metrics JSONB, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    PRIMARY KEY (id), 
    CONSTRAINT ck_predictions_category_required CHECK ((prediction_type = 'total_expense' AND category_id IS NULL) OR (prediction_type = 'category_expense' AND category_id IS NOT NULL)), 
    CONSTRAINT ck_predictions_nonnegative_amount CHECK (predicted_amount >= 0 AND predicted_amount <> 'NaN'::numeric), 
    CONSTRAINT ck_predictions_type CHECK (prediction_type IN ('total_expense', 'category_expense')), 
    CONSTRAINT ck_predictions_expense_only CHECK (transaction_type = 'expense'), 
    CONSTRAINT ck_predictions_upper_bound CHECK (upper_bound IS NULL OR (upper_bound >= predicted_amount AND upper_bound <> 'NaN'::numeric)), 
    CONSTRAINT ck_predictions_lower_bound CHECK (lower_bound IS NULL OR (lower_bound >= 0 AND lower_bound <= predicted_amount)), 
    CONSTRAINT ck_predictions_valid_period CHECK (period_end >= period_start), 
    CONSTRAINT ck_predictions_training_records CHECK (training_records >= 0), 
    CONSTRAINT fk_prediction_category_owner_type FOREIGN KEY(category_id, user_id, transaction_type) REFERENCES categories (id, user_id, transaction_type) ON DELETE CASCADE, 
    FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE
);

CREATE INDEX ix_predictions_user_period ON predictions (user_id, period_start, period_end);

CREATE TABLE transactions (
    id UUID NOT NULL, 
    user_id UUID NOT NULL, 
    category_id UUID, 
    transaction_type VARCHAR(20) NOT NULL, 
    amount NUMERIC(14, 2) NOT NULL, 
    transaction_date DATE NOT NULL, 
    payment_mode VARCHAR(50), 
    location VARCHAR(255), 
    notes TEXT, 
    source VARCHAR(30) DEFAULT 'manual' NOT NULL, 
    external_id VARCHAR(255), 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    PRIMARY KEY (id), 
    CONSTRAINT ck_transactions_positive_amount CHECK (amount > 0 AND amount <> 'NaN'::numeric), 
    CONSTRAINT ck_transactions_source CHECK (source IN ('manual', 'voice', 'receipt', 'upi', 'dataset')), 
    CONSTRAINT ck_transactions_type CHECK (transaction_type IN ('income', 'expense')), 
    CONSTRAINT fk_transaction_category_owner_type FOREIGN KEY(category_id, user_id, transaction_type) REFERENCES categories (id, user_id, transaction_type), 
    FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE, 
    CONSTRAINT uq_transaction_owner UNIQUE (id, user_id), 
    CONSTRAINT uq_transaction_external_reference UNIQUE (user_id, source, external_id)
);

CREATE INDEX ix_transactions_category_id ON transactions (category_id);

CREATE INDEX ix_transactions_user_date ON transactions (user_id, transaction_date);

CREATE INDEX ix_transactions_user_type ON transactions (user_id, transaction_type);

CREATE TABLE anomalies (
    id UUID NOT NULL, 
    user_id UUID NOT NULL, 
    transaction_id UUID NOT NULL, 
    anomaly_type VARCHAR(50) NOT NULL, 
    anomaly_score FLOAT, 
    severity VARCHAR(20) NOT NULL, 
    reason TEXT NOT NULL, 
    detection_details JSONB, 
    model_name VARCHAR(100) NOT NULL, 
    model_version VARCHAR(50) NOT NULL, 
    status VARCHAR(20) DEFAULT 'pending' NOT NULL, 
    user_feedback TEXT, 
    detected_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    reviewed_at TIMESTAMP WITH TIME ZONE, 
    PRIMARY KEY (id), 
    CONSTRAINT ck_anomalies_severity CHECK (severity IN ('low', 'medium', 'high')), 
    CONSTRAINT ck_anomalies_status CHECK (status IN ('pending', 'reviewed', 'dismissed', 'confirmed')), 
    CONSTRAINT fk_anomaly_transaction_owner FOREIGN KEY(transaction_id, user_id) REFERENCES transactions (id, user_id) ON DELETE CASCADE, 
    FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE, 
    CONSTRAINT uq_transaction_anomaly UNIQUE (transaction_id, anomaly_type, model_version)
);

CREATE INDEX ix_anomalies_transaction_id ON anomalies (transaction_id);

CREATE INDEX ix_anomalies_user_detected ON anomalies (user_id, detected_at);

CREATE INDEX ix_anomalies_user_status ON anomalies (user_id, status);

CREATE TABLE group_expenses (
    id UUID NOT NULL, 
    group_id UUID NOT NULL, 
    paid_by UUID NOT NULL, 
    description VARCHAR(255) NOT NULL, 
    notes TEXT, 
    amount NUMERIC(14, 2) NOT NULL, 
    split_type VARCHAR(20) DEFAULT 'equal' NOT NULL, 
    expense_date DATE NOT NULL, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    PRIMARY KEY (id), 
    CONSTRAINT ck_group_expenses_split_type CHECK (split_type IN ('equal', 'exact', 'percentage')), 
    CONSTRAINT ck_group_expenses_positive_amount CHECK (amount > 0), 
    FOREIGN KEY(group_id) REFERENCES expense_groups (id) ON DELETE CASCADE, 
    CONSTRAINT fk_group_expense_payer FOREIGN KEY(paid_by, group_id) REFERENCES group_members (id, group_id), 
    CONSTRAINT uq_group_expense_identity UNIQUE (id, group_id)
);

CREATE INDEX ix_group_expenses_date ON group_expenses (group_id, expense_date);

CREATE TABLE scanned_documents (
    id UUID NOT NULL, 
    user_id UUID NOT NULL, 
    transaction_id UUID, 
    document_type VARCHAR(20) NOT NULL, 
    original_filename VARCHAR(255), 
    file_hash VARCHAR(64), 
    extracted_text TEXT, 
    extracted_data JSONB, 
    confidence_score NUMERIC(5, 2), 
    status VARCHAR(20) DEFAULT 'pending' NOT NULL, 
    error_message TEXT, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    PRIMARY KEY (id), 
    CONSTRAINT ck_scanned_documents_type CHECK (document_type IN ('receipt', 'upi')), 
    CONSTRAINT ck_scanned_documents_status CHECK (status IN ('pending', 'processing', 'extracted', 'confirmed', 'failed', 'rejected')), 
    CONSTRAINT ck_scanned_documents_confidence CHECK (confidence_score IS NULL OR (confidence_score >= 0 AND confidence_score <= 100)), 
    CONSTRAINT fk_scanned_document_transaction_owner FOREIGN KEY(transaction_id, user_id) REFERENCES transactions (id, user_id) ON DELETE CASCADE, 
    FOREIGN KEY(user_id) REFERENCES users (id) ON DELETE CASCADE, 
    UNIQUE (transaction_id)
);

CREATE INDEX ix_scanned_documents_user_hash ON scanned_documents (user_id, file_hash);

CREATE INDEX ix_scanned_documents_user_status ON scanned_documents (user_id, status);

CREATE TABLE settlements (
    id UUID NOT NULL, 
    group_id UUID NOT NULL, 
    paid_by UUID NOT NULL, 
    paid_to UUID NOT NULL, 
    amount NUMERIC(14, 2) NOT NULL, 
    settlement_date DATE NOT NULL, 
    payment_mode VARCHAR(50), 
    notes TEXT, 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    PRIMARY KEY (id), 
    CONSTRAINT ck_settlements_positive_amount CHECK (amount > 0), 
    CONSTRAINT ck_settlements_different_members CHECK (paid_by <> paid_to), 
    FOREIGN KEY(group_id) REFERENCES expense_groups (id) ON DELETE CASCADE, 
    CONSTRAINT fk_settlement_sender FOREIGN KEY(paid_by, group_id) REFERENCES group_members (id, group_id), 
    CONSTRAINT fk_settlement_receiver FOREIGN KEY(paid_to, group_id) REFERENCES group_members (id, group_id)
);

CREATE INDEX ix_settlements_group_date ON settlements (group_id, settlement_date);

CREATE TABLE expense_splits (
    id UUID NOT NULL, 
    group_expense_id UUID NOT NULL, 
    group_id UUID NOT NULL, 
    member_id UUID NOT NULL, 
    share_amount NUMERIC(14, 2) NOT NULL, 
    percentage NUMERIC(7, 4), 
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
    PRIMARY KEY (id), 
    CONSTRAINT ck_expense_splits_percentage CHECK (percentage IS NULL OR (percentage >= 0 AND percentage <= 100)), 
    CONSTRAINT ck_expense_splits_share_amount CHECK (share_amount >= 0), 
    CONSTRAINT fk_split_group_expense FOREIGN KEY(group_expense_id, group_id) REFERENCES group_expenses (id, group_id) ON DELETE CASCADE, 
    CONSTRAINT fk_split_group_member FOREIGN KEY(member_id, group_id) REFERENCES group_members (id, group_id), 
    CONSTRAINT uq_expense_member_split UNIQUE (group_expense_id, member_id)
);

CREATE INDEX ix_expense_splits_member ON expense_splits (member_id);

INSERT INTO alembic_version (version_num) VALUES ('7c819f34798c') RETURNING alembic_version.version_num;

COMMIT;

