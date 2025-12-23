-- Decoda Health Database Schema - Normalized (No JSONB)
-- Database: decoda
-- User: postgres

-- ===================================================================
-- PATIENTS AND RELATED TABLES
-- ===================================================================

-- Main patients table
CREATE TABLE IF NOT EXISTS patients (
    id VARCHAR(255) PRIMARY KEY,
    first_name VARCHAR(255),
    last_name VARCHAR(255),
    phone_number VARCHAR(50),
    email VARCHAR(255),
    address TEXT,
    address_line_two TEXT,
    address_valid BOOLEAN,
    city VARCHAR(255),
    state VARCHAR(100),
    country VARCHAR(100),
    zip_code VARCHAR(20),
    date_of_birth DATE,
    gender VARCHAR(50),
    goal_weight DECIMAL(10, 2),
    appointment_count INTEGER DEFAULT 0,
    credit_balance DECIMAL(10, 2) DEFAULT 0,
    total_spent DECIMAL(10, 2) DEFAULT 0,
    is_archived BOOLEAN DEFAULT FALSE,
    opted_out_of_sms BOOLEAN DEFAULT FALSE,
    on_scheduling_blacklist BOOLEAN DEFAULT FALSE,
    surcharge_disabled BOOLEAN DEFAULT FALSE,
    patient_type VARCHAR(50),
    location_id VARCHAR(255),
    primary_location_id VARCHAR(255),
    primary_location_name VARCHAR(255),
    preferred_provider_id VARCHAR(255),
    dosespot_patient_id VARCHAR(255),
    external_id VARCHAR(255),
    last_appointment_date TIMESTAMP,
    created_date TIMESTAMP NOT NULL,
    updated_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Patient measurements
CREATE TABLE IF NOT EXISTS patient_measurements (
    id SERIAL PRIMARY KEY,
    patient_id VARCHAR(255) NOT NULL REFERENCES patients(id) ON DELETE CASCADE,
    height DECIMAL(10, 2),
    weight DECIMAL(10, 2),
    systolic_bp DECIMAL(10, 2),
    diastolic_bp DECIMAL(10, 2),
    measurement_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Patient medications
CREATE TABLE IF NOT EXISTS patient_medications (
    id VARCHAR(255) PRIMARY KEY,
    patient_id VARCHAR(255) NOT NULL REFERENCES patients(id) ON DELETE CASCADE,
    medication_name VARCHAR(500),
    dosage VARCHAR(255),
    frequency VARCHAR(255),
    is_archived BOOLEAN DEFAULT FALSE,
    created_date TIMESTAMP NOT NULL,
    updated_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Patient memberships
CREATE TABLE IF NOT EXISTS patient_memberships (
    id SERIAL PRIMARY KEY,
    patient_id VARCHAR(255) NOT NULL REFERENCES patients(id) ON DELETE CASCADE,
    membership_id VARCHAR(255),
    membership_name VARCHAR(255),
    start_date TIMESTAMP,
    end_date TIMESTAMP,
    status VARCHAR(50),
    created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Patient tags
CREATE TABLE IF NOT EXISTS patient_tags (
    id SERIAL PRIMARY KEY,
    patient_id VARCHAR(255) NOT NULL REFERENCES patients(id) ON DELETE CASCADE,
    tag_name VARCHAR(255) NOT NULL,
    tag_value TEXT,
    created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(patient_id, tag_name)
);

-- ===================================================================
-- LOCATIONS TABLE
-- ===================================================================

CREATE TABLE IF NOT EXISTS locations (
    id VARCHAR(255) PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    is_virtual BOOLEAN DEFAULT FALSE,
    address_line_one TEXT,
    address_line_two TEXT,
    city VARCHAR(255),
    state VARCHAR(100),
    zip_code VARCHAR(20),
    country VARCHAR(100),
    phone_number VARCHAR(50),
    email VARCHAR(255),
    photo_url TEXT,
    review_link TEXT,
    latitude DECIMAL(10, 7),
    longitude DECIMAL(10, 7),
    timezone VARCHAR(100),
    spakinect_location_id VARCHAR(255),
    dosespot_clinic_id VARCHAR(255),
    dosespot_clinic_key VARCHAR(255),
    external_id VARCHAR(255),
    description TEXT,
    is_archived BOOLEAN DEFAULT FALSE,
    created_date TIMESTAMP NOT NULL,
    updated_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Location taxes
CREATE TABLE IF NOT EXISTS location_taxes (
    id SERIAL PRIMARY KEY,
    location_id VARCHAR(255) NOT NULL REFERENCES locations(id) ON DELETE CASCADE,
    tax_name VARCHAR(255),
    tax_rate DECIMAL(5, 4),
    tax_type VARCHAR(100),
    created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ===================================================================
-- PROVIDERS AND RELATED TABLES
-- ===================================================================

CREATE TABLE IF NOT EXISTS providers (
    id VARCHAR(255) PRIMARY KEY,
    first_name VARCHAR(255),
    last_name VARCHAR(255),
    email VARCHAR(255),
    phone_number VARCHAR(50),
    user_type VARCHAR(50),
    address TEXT,
    address_line_two TEXT,
    city VARCHAR(255),
    state VARCHAR(100),
    zip_code VARCHAR(20),
    country VARCHAR(100),
    address_valid BOOLEAN,
    location_id VARCHAR(255),
    primary_location_id VARCHAR(255),
    bio TEXT,
    profile_image TEXT,
    national_provider_identifier VARCHAR(100),
    dosespot_user_id VARCHAR(255),
    booking_capacity INTEGER DEFAULT 1,
    show_weekends_on_calendar BOOLEAN DEFAULT TRUE,
    show_cancelled_appointments BOOLEAN DEFAULT FALSE,
    start_calendar_hour INTEGER DEFAULT 0,
    end_calendar_hour INTEGER DEFAULT 23,
    calendar_grid_interval INTEGER,
    appointment_time_step_minutes INTEGER,
    show_translucent_past_events BOOLEAN DEFAULT TRUE,
    show_ghost_event BOOLEAN DEFAULT FALSE,
    show_ids BOOLEAN DEFAULT FALSE,
    show_messages_box BOOLEAN DEFAULT TRUE,
    show_deleted_providers BOOLEAN DEFAULT FALSE,
    has_google_calendar BOOLEAN DEFAULT FALSE,
    send_gcal_invites BOOLEAN DEFAULT FALSE,
    auto_sign_off_notes BOOLEAN DEFAULT TRUE,
    external_id VARCHAR(255),
    firebase_uid VARCHAR(255),
    is_archived BOOLEAN DEFAULT FALSE,
    last_active TIMESTAMP,
    created_date TIMESTAMP NOT NULL,
    updated_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Provider roles
CREATE TABLE IF NOT EXISTS provider_roles (
    id VARCHAR(255) PRIMARY KEY,
    provider_id VARCHAR(255) NOT NULL REFERENCES providers(id) ON DELETE CASCADE,
    role_name VARCHAR(255) NOT NULL,
    user_type VARCHAR(50),
    created_date TIMESTAMP NOT NULL,
    updated_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Provider permissions
CREATE TABLE IF NOT EXISTS provider_permissions (
    id SERIAL PRIMARY KEY,
    provider_id VARCHAR(255) NOT NULL REFERENCES providers(id) ON DELETE CASCADE,
    permission_name VARCHAR(255) NOT NULL,
    permission_value VARCHAR(255),
    created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(provider_id, permission_name)
);

-- Provider visible locations (many-to-many)
CREATE TABLE IF NOT EXISTS provider_visible_locations (
    provider_id VARCHAR(255) NOT NULL REFERENCES providers(id) ON DELETE CASCADE,
    location_id VARCHAR(255) NOT NULL REFERENCES locations(id) ON DELETE CASCADE,
    created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (provider_id, location_id)
);

-- ===================================================================
-- SERVICES AND RELATED TABLES
-- ===================================================================

CREATE TABLE IF NOT EXISTS services (
    id VARCHAR(255) PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    description TEXT,
    duration INTEGER,
    color VARCHAR(50),
    price DECIMAL(10, 2),
    display_price DECIMAL(10, 2),
    cost_of_service DECIMAL(10, 2),
    estimated BOOLEAN DEFAULT FALSE,
    booking_fee INTEGER,
    booking_fee_text TEXT,
    booking_fee_percentage DECIMAL(5, 2),
    cancellation_cost INTEGER,
    hours_before_cancelling_costs INTEGER,
    cancellation_fee_pct_within_24h DECIMAL(5, 2),
    cancellation_fee_pct_within_48h DECIMAL(5, 2),
    refund_booking_fee_before_48h BOOLEAN DEFAULT FALSE,
    hours_before_booking_fee_refundable INTEGER,
    reminder_minutes_before INTEGER,
    follow_up_minutes_after INTEGER,
    follow_up_sms_template TEXT,
    confirmation_sms_template TEXT,
    cancellation_sms_template TEXT,
    no_show_sms_template TEXT,
    override_notice_sms_template TEXT,
    reminder_sms_template TEXT,
    short_notice_block INTEGER,
    visibility VARCHAR(50),
    minutes_before_rebooking_allowed INTEGER,
    allow_individual_provider_booking BOOLEAN DEFAULT FALSE,
    display_order INTEGER DEFAULT 0,
    reserved_time_minutes INTEGER,
    category VARCHAR(100),
    brand_name VARCHAR(255),
    unit VARCHAR(50),
    sort_order INTEGER,
    is_double_bookable BOOLEAN DEFAULT TRUE,
    is_popular BOOLEAN DEFAULT FALSE,
    only_bookable_over_the_phone BOOLEAN DEFAULT FALSE,
    credit_card_required BOOLEAN DEFAULT FALSE,
    collect_credit_card BOOLEAN DEFAULT FALSE,
    taxable BOOLEAN DEFAULT FALSE,
    allow_custom_pricing BOOLEAN DEFAULT FALSE,
    internal_notes TEXT,
    auto_gfe_treatments TEXT,
    num_bookings INTEGER DEFAULT 0,
    created_date TIMESTAMP NOT NULL,
    updated_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Service locations (many-to-many)
CREATE TABLE IF NOT EXISTS service_locations (
    service_id VARCHAR(255) NOT NULL REFERENCES services(id) ON DELETE CASCADE,
    location_id VARCHAR(255) NOT NULL REFERENCES locations(id) ON DELETE CASCADE,
    created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (service_id, location_id)
);

-- Service providers (many-to-many)
CREATE TABLE IF NOT EXISTS service_providers (
    service_id VARCHAR(255) NOT NULL REFERENCES services(id) ON DELETE CASCADE,
    provider_id VARCHAR(255) NOT NULL REFERENCES providers(id) ON DELETE CASCADE,
    created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (service_id, provider_id)
);

-- Service forms
CREATE TABLE IF NOT EXISTS service_forms (
    id SERIAL PRIMARY KEY,
    service_id VARCHAR(255) NOT NULL REFERENCES services(id) ON DELETE CASCADE,
    form_id VARCHAR(255),
    form_name VARCHAR(255),
    form_url TEXT,
    is_required BOOLEAN DEFAULT FALSE,
    created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ===================================================================
-- APPOINTMENTS AND RELATED TABLES
-- ===================================================================

CREATE TABLE IF NOT EXISTS appointments (
    id VARCHAR(255) PRIMARY KEY,
    title VARCHAR(500),
    start_time TIMESTAMP NOT NULL,
    end_time TIMESTAMP NOT NULL,
    event_type VARCHAR(50),
    status VARCHAR(50),
    location_id VARCHAR(255) REFERENCES locations(id),
    location_is_virtual BOOLEAN,
    recurring_event_id VARCHAR(255),
    capacity INTEGER,
    created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Appointment attendees
CREATE TABLE IF NOT EXISTS appointment_attendees (
    id SERIAL PRIMARY KEY,
    appointment_id VARCHAR(255) NOT NULL REFERENCES appointments(id) ON DELETE CASCADE,
    user_id VARCHAR(255) NOT NULL,
    user_first_name VARCHAR(255),
    user_last_name VARCHAR(255),
    user_email VARCHAR(255),
    user_phone_number VARCHAR(50),
    user_type VARCHAR(50),
    invite_status VARCHAR(50),
    created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(appointment_id, user_id)
);

-- Appointment services
CREATE TABLE IF NOT EXISTS appointment_services (
    id SERIAL PRIMARY KEY,
    appointment_id VARCHAR(255) NOT NULL REFERENCES appointments(id) ON DELETE CASCADE,
    service_id VARCHAR(255) REFERENCES services(id),
    service_name VARCHAR(255),
    service_duration INTEGER,
    service_color VARCHAR(50),
    provider_id VARCHAR(255) REFERENCES providers(id),
    start_time TIMESTAMP,
    end_time TIMESTAMP,
    external_id VARCHAR(255),
    is_archived BOOLEAN DEFAULT FALSE,
    created_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ===================================================================
-- INDEXES FOR PERFORMANCE
-- ===================================================================

-- Patients indexes
CREATE INDEX IF NOT EXISTS idx_patients_last_name ON patients(last_name);
CREATE INDEX IF NOT EXISTS idx_patients_first_name ON patients(first_name);
CREATE INDEX IF NOT EXISTS idx_patients_email ON patients(email);
CREATE INDEX IF NOT EXISTS idx_patients_phone ON patients(phone_number);
CREATE INDEX IF NOT EXISTS idx_patients_created_date ON patients(created_date);
CREATE INDEX IF NOT EXISTS idx_patients_archived ON patients(is_archived);

-- Patient measurements indexes
CREATE INDEX IF NOT EXISTS idx_patient_measurements_patient_id ON patient_measurements(patient_id);
CREATE INDEX IF NOT EXISTS idx_patient_measurements_date ON patient_measurements(measurement_date);

-- Patient medications indexes
CREATE INDEX IF NOT EXISTS idx_patient_medications_patient_id ON patient_medications(patient_id);
CREATE INDEX IF NOT EXISTS idx_patient_medications_archived ON patient_medications(is_archived);

-- Patient memberships indexes
CREATE INDEX IF NOT EXISTS idx_patient_memberships_patient_id ON patient_memberships(patient_id);

-- Patient tags indexes
CREATE INDEX IF NOT EXISTS idx_patient_tags_patient_id ON patient_tags(patient_id);
CREATE INDEX IF NOT EXISTS idx_patient_tags_name ON patient_tags(tag_name);

-- Appointments indexes
CREATE INDEX IF NOT EXISTS idx_appointments_start_time ON appointments(start_time);
CREATE INDEX IF NOT EXISTS idx_appointments_end_time ON appointments(end_time);
CREATE INDEX IF NOT EXISTS idx_appointments_status ON appointments(status);
CREATE INDEX IF NOT EXISTS idx_appointments_event_type ON appointments(event_type);
CREATE INDEX IF NOT EXISTS idx_appointments_location_id ON appointments(location_id);

-- Appointment attendees indexes
CREATE INDEX IF NOT EXISTS idx_appointment_attendees_appointment_id ON appointment_attendees(appointment_id);
CREATE INDEX IF NOT EXISTS idx_appointment_attendees_user_id ON appointment_attendees(user_id);
CREATE INDEX IF NOT EXISTS idx_appointment_attendees_type ON appointment_attendees(user_type);

-- Appointment services indexes
CREATE INDEX IF NOT EXISTS idx_appointment_services_appointment_id ON appointment_services(appointment_id);
CREATE INDEX IF NOT EXISTS idx_appointment_services_service_id ON appointment_services(service_id);
CREATE INDEX IF NOT EXISTS idx_appointment_services_provider_id ON appointment_services(provider_id);

-- Services indexes
CREATE INDEX IF NOT EXISTS idx_services_name ON services(name);
CREATE INDEX IF NOT EXISTS idx_services_category ON services(category);
CREATE INDEX IF NOT EXISTS idx_services_visibility ON services(visibility);
CREATE INDEX IF NOT EXISTS idx_services_display_order ON services(display_order);

-- Service locations indexes
CREATE INDEX IF NOT EXISTS idx_service_locations_service_id ON service_locations(service_id);
CREATE INDEX IF NOT EXISTS idx_service_locations_location_id ON service_locations(location_id);

-- Service providers indexes
CREATE INDEX IF NOT EXISTS idx_service_providers_service_id ON service_providers(service_id);
CREATE INDEX IF NOT EXISTS idx_service_providers_provider_id ON service_providers(provider_id);

-- Locations indexes
CREATE INDEX IF NOT EXISTS idx_locations_name ON locations(name);
CREATE INDEX IF NOT EXISTS idx_locations_archived ON locations(is_archived);
CREATE INDEX IF NOT EXISTS idx_locations_virtual ON locations(is_virtual);
CREATE INDEX IF NOT EXISTS idx_locations_timezone ON locations(timezone);

-- Providers indexes
CREATE INDEX IF NOT EXISTS idx_providers_name ON providers(last_name, first_name);
CREATE INDEX IF NOT EXISTS idx_providers_email ON providers(email);
CREATE INDEX IF NOT EXISTS idx_providers_archived ON providers(is_archived);
CREATE INDEX IF NOT EXISTS idx_providers_type ON providers(user_type);
CREATE INDEX IF NOT EXISTS idx_providers_firebase_uid ON providers(firebase_uid);

-- Provider roles indexes
CREATE INDEX IF NOT EXISTS idx_provider_roles_provider_id ON provider_roles(provider_id);
CREATE INDEX IF NOT EXISTS idx_provider_roles_name ON provider_roles(role_name);

-- Provider permissions indexes
CREATE INDEX IF NOT EXISTS idx_provider_permissions_provider_id ON provider_permissions(provider_id);

-- ===================================================================
-- TRIGGERS FOR AUTO-UPDATING TIMESTAMPS
-- ===================================================================

CREATE OR REPLACE FUNCTION update_updated_date_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_date = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

CREATE TRIGGER update_patients_updated_date BEFORE UPDATE ON patients
    FOR EACH ROW EXECUTE FUNCTION update_updated_date_column();

CREATE TRIGGER update_appointments_updated_date BEFORE UPDATE ON appointments
    FOR EACH ROW EXECUTE FUNCTION update_updated_date_column();

CREATE TRIGGER update_services_updated_date BEFORE UPDATE ON services
    FOR EACH ROW EXECUTE FUNCTION update_updated_date_column();

CREATE TRIGGER update_providers_updated_date BEFORE UPDATE ON providers
    FOR EACH ROW EXECUTE FUNCTION update_updated_date_column();

CREATE TRIGGER update_locations_updated_date BEFORE UPDATE ON locations
    FOR EACH ROW EXECUTE FUNCTION update_updated_date_column();

-- ===================================================================
-- GRANT PERMISSIONS
-- ===================================================================

GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO postgres;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO postgres;

