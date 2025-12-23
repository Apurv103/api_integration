import psycopg2
from psycopg2.extras import execute_values
import requests
import json
from typing import List, Dict, Any, Optional
from datetime import datetime
import sys


class Config:
    """Configuration loader"""
    
    def __init__(self, config_file='config.json'):
        with open(config_file, 'r') as f:
            self.config = json.load(f)
    
    @property
    def api_email(self):
        return self.config['api']['email']
    
    @property
    def api_password(self):
        return self.config['api']['password']
    
    @property
    def api_tenant(self):
        return self.config['api']['tenant']
    
    @property
    def api_key(self):
        return self.config['api']['api_key']
    
    @property
    def db_host(self):
        return self.config['database']['host']
    
    @property
    def db_port(self):
        return self.config['database']['port']
    
    @property
    def db_name(self):
        return self.config['database']['database']
    
    @property
    def db_user(self):
        return self.config['database']['user']
    
    @property
    def db_password(self):
        return self.config['database']['password']
    
    @property
    def patients_per_page(self):
        return self.config['sync']['patients_per_page']
    
    @property
    def timezone(self):
        return self.config['sync']['timezone']


class DecodaAPI:
    """Simplified API client"""
    
    def __init__(self, config: Config):
        self.config = config
        self.base_url = "https://api.decodahealth.com"
        self.auth_url = f"https://identitytoolkit.googleapis.com/v1/accounts:signInWithPassword?key={config.api_key}"
        self.id_token = None
    
    def login(self):
        """Authenticate with API"""
        payload = {
            "returnSecureToken": True,
            "email": self.config.api_email,
            "password": self.config.api_password,
            "clientType": "CLIENT_TYPE_WEB"
        }
        
        response = requests.post(self.auth_url, json=payload)
        response.raise_for_status()
        
        auth_data = response.json()
        self.id_token = auth_data.get("idToken")
        
        print(f"✓ Authenticated as {auth_data.get('email')}")
        return auth_data
    
    def _headers(self):
        """Get request headers"""
        return {
            "Authorization": f"Bearer {self.id_token}",
            "Content-Type": "application/json",
            "TENANT": self.config.api_tenant
        }
    
    def _request(self, endpoint: str, params: Optional[Dict] = None) -> Any:
        """Make API request"""
        url = f"{self.base_url}{endpoint}"
        
        # Handle array parameters
        if params:
            from urllib.parse import urlencode, quote
            query_params = []
            for key, value in params.items():
                if isinstance(value, list):
                    for item in value:
                        query_params.append(f"{key}={quote(str(item))}")
                else:
                    query_params.append(f"{key}={quote(str(value))}")
            
            if query_params:
                url = f"{url}?{'&'.join(query_params)}"
        
        response = requests.get(url, headers=self._headers())
        response.raise_for_status()
        return response.json()
    
    def get_patients(self, page=1, per_page=100):
        """Fetch patients"""
        params = {
            "sortBy": "last_name",
            "sortDirection": "asc",
            "page": page,
            "perPage": per_page,
            "tz": self.config.timezone
        }
        return self._request("/user/patient/table", params)
    
    def get_appointments(self):
        """Fetch appointments"""
        from datetime import timedelta
        start_date = datetime.utcnow() - timedelta(days=7)
        end_date = datetime.utcnow() + timedelta(days=30)
        
        params = {
            "start": start_date.strftime("%Y-%m-%dT%H:%M:%S.000Z"),
            "end": end_date.strftime("%Y-%m-%dT%H:%M:%S.999Z"),
            "types": ["APPOINTMENT", "BLOCK"]
        }
        return self._request("/check-in/calendar/event/list", params)
    
    def get_services(self):
        """Fetch services"""
        return self._request("/admin/services/list")
    
    def get_locations(self):
        """Fetch locations"""
        return self._request("/check-in/calendar/locations")
    
    def get_providers(self):
        """Fetch providers"""
        return self._request("/admin/providers/list")


class DatabaseSync:
    """Idempotent database sync"""
    
    def __init__(self, config: Config, api: DecodaAPI):
        self.config = config
        self.api = api
        self.conn = None
    
    def connect(self):
        """Connect to database"""
        self.conn = psycopg2.connect(
            host=self.config.db_host,
            port=self.config.db_port,
            database=self.config.db_name,
            user=self.config.db_user,
            password=self.config.db_password
        )
        print(f"✓ Connected to database: {self.config.db_name}")
    
    def disconnect(self):
        """Disconnect from database"""
        if self.conn:
            self.conn.close()
    
    def _parse_datetime(self, dt_string: str) -> Optional[datetime]:
        """Parse ISO datetime"""
        if not dt_string:
            return None
        try:
            if dt_string.endswith('Z'):
                dt_string = dt_string[:-1] + '+00:00'
            return datetime.fromisoformat(dt_string.replace('Z', '+00:00'))
        except:
            return None
    
    def sync_patients(self):
        """Sync patients and related data (IDEMPOTENT)"""
        print("\n" + "=" * 60)
        print("SYNCING PATIENTS")
        print("=" * 60)
        
        response = self.api.get_patients(per_page=self.config.patients_per_page)
        patients = response.get('data', [])
        
        if not patients:
            print("⚠ No patients found")
            return
        
        print(f"Found {len(patients)} patients")
        
        cursor = self.conn.cursor()
        
        # Sync main patients table
        patient_query = """
            INSERT INTO patients (
                id, first_name, last_name, phone_number, email,
                address, address_line_two, address_valid,
                city, state, country, zip_code,
                date_of_birth, gender, goal_weight,
                appointment_count, credit_balance, total_spent,
                is_archived, opted_out_of_sms, on_scheduling_blacklist, surcharge_disabled,
                patient_type, location_id, primary_location_id, primary_location_name,
                preferred_provider_id, dosespot_patient_id, external_id,
                last_appointment_date, created_date
            ) VALUES %s
            ON CONFLICT (id) DO UPDATE SET
                first_name = EXCLUDED.first_name,
                last_name = EXCLUDED.last_name,
                phone_number = EXCLUDED.phone_number,
                email = EXCLUDED.email,
                address = EXCLUDED.address,
                address_line_two = EXCLUDED.address_line_two,
                address_valid = EXCLUDED.address_valid,
                city = EXCLUDED.city,
                state = EXCLUDED.state,
                country = EXCLUDED.country,
                zip_code = EXCLUDED.zip_code,
                date_of_birth = EXCLUDED.date_of_birth,
                gender = EXCLUDED.gender,
                goal_weight = EXCLUDED.goal_weight,
                appointment_count = EXCLUDED.appointment_count,
                credit_balance = EXCLUDED.credit_balance,
                total_spent = EXCLUDED.total_spent,
                is_archived = EXCLUDED.is_archived,
                opted_out_of_sms = EXCLUDED.opted_out_of_sms,
                on_scheduling_blacklist = EXCLUDED.on_scheduling_blacklist,
                surcharge_disabled = EXCLUDED.surcharge_disabled,
                patient_type = EXCLUDED.patient_type,
                location_id = EXCLUDED.location_id,
                primary_location_id = EXCLUDED.primary_location_id,
                primary_location_name = EXCLUDED.primary_location_name,
                preferred_provider_id = EXCLUDED.preferred_provider_id,
                dosespot_patient_id = EXCLUDED.dosespot_patient_id,
                external_id = EXCLUDED.external_id,
                last_appointment_date = EXCLUDED.last_appointment_date,
                updated_date = CURRENT_TIMESTAMP
        """
        
        patient_values = []
        for p in patients:
            patient_values.append((
                p.get('id'), p.get('firstName'), p.get('lastName'), p.get('phoneNumber'), p.get('email'),
                p.get('address'), p.get('addressLineTwo'), p.get('addressValid'),
                p.get('city'), p.get('state'), p.get('country'), p.get('zipCode'),
                self._parse_datetime(p.get('dateOfBirth')), p.get('gender'), p.get('goalWeight'),
                p.get('appointmentCount', 0), p.get('creditBalance', 0), p.get('totalSpent', 0),
                p.get('isArchived', False), p.get('optedOutOfSms', False), 
                p.get('onSchedulingBlacklist', False), p.get('surchargeDisabled', False),
                p.get('type'), p.get('locationId'), p.get('primaryLocationId'), p.get('primaryLocationName'),
                p.get('preferredProviderId'), p.get('dosespotPatientId'), p.get('externalId'),
                self._parse_datetime(p.get('lastAppointmentDate')), self._parse_datetime(p.get('createdDate'))
            ))
        
        execute_values(cursor, patient_query, patient_values)
        print(f"✓ Synced {len(patient_values)} patients")
        
        # Sync measurements
        measurement_count = 0
        for p in patients:
            patient_id = p.get('id')
            measurements = p.get('measurements', [])
            
            if measurements:
                # Delete existing measurements for this patient (idempotent)
                cursor.execute("DELETE FROM patient_measurements WHERE patient_id = %s", (patient_id,))
                
                measurement_values = []
                for m in measurements:
                    measurement_values.append((
                        patient_id,
                        m.get('height'),
                        m.get('weight'),
                        m.get('systolicBp'),
                        m.get('diastolicBp')
                    ))
                
                if measurement_values:
                    execute_values(cursor, """
                        INSERT INTO patient_measurements (patient_id, height, weight, systolic_bp, diastolic_bp)
                        VALUES %s
                    """, measurement_values)
                    measurement_count += len(measurement_values)
        
        print(f"✓ Synced {measurement_count} measurements")
        
        # Sync medications
        medication_count = 0
        for p in patients:
            patient_id = p.get('id')
            medications = p.get('medications', [])
            
            if medications:
                for med in medications:
                    cursor.execute("""
                        INSERT INTO patient_medications (id, patient_id, medication_name, is_archived, created_date)
                        VALUES (%s, %s, %s, %s, %s)
                        ON CONFLICT (id) DO UPDATE SET
                            medication_name = EXCLUDED.medication_name,
                            is_archived = EXCLUDED.is_archived,
                            updated_date = CURRENT_TIMESTAMP
                    """, (
                        med.get('id'),
                        patient_id,
                        med.get('name', 'Unknown'),
                        med.get('isArchived', False),
                        self._parse_datetime(med.get('createdDate'))
                    ))
                    medication_count += 1
        
        print(f"✓ Synced {medication_count} medications")
        
        self.conn.commit()
        cursor.close()
    
    def sync_locations(self):
        """Sync locations (IDEMPOTENT)"""
        print("\n" + "=" * 60)
        print("SYNCING LOCATIONS")
        print("=" * 60)
        
        locations = self.api.get_locations()
        
        if not locations:
            print("⚠ No locations found")
            return
        
        print(f"Found {len(locations)} locations")
        
        cursor = self.conn.cursor()
        
        location_query = """
            INSERT INTO locations (
                id, name, is_virtual, address_line_one, address_line_two,
                city, state, zip_code, country, phone_number, email,
                photo_url, review_link, latitude, longitude, timezone,
                spakinect_location_id, dosespot_clinic_id, dosespot_clinic_key, external_id,
                description, is_archived, created_date
            ) VALUES %s
            ON CONFLICT (id) DO UPDATE SET
                name = EXCLUDED.name,
                is_virtual = EXCLUDED.is_virtual,
                address_line_one = EXCLUDED.address_line_one,
                address_line_two = EXCLUDED.address_line_two,
                city = EXCLUDED.city,
                state = EXCLUDED.state,
                zip_code = EXCLUDED.zip_code,
                country = EXCLUDED.country,
                phone_number = EXCLUDED.phone_number,
                email = EXCLUDED.email,
                photo_url = EXCLUDED.photo_url,
                review_link = EXCLUDED.review_link,
                latitude = EXCLUDED.latitude,
                longitude = EXCLUDED.longitude,
                timezone = EXCLUDED.timezone,
                spakinect_location_id = EXCLUDED.spakinect_location_id,
                dosespot_clinic_id = EXCLUDED.dosespot_clinic_id,
                dosespot_clinic_key = EXCLUDED.dosespot_clinic_key,
                external_id = EXCLUDED.external_id,
                description = EXCLUDED.description,
                is_archived = EXCLUDED.is_archived,
                updated_date = CURRENT_TIMESTAMP
        """
        
        location_values = []
        for loc in locations:
            location_values.append((
                loc.get('id'), loc.get('name'), loc.get('isVirtual', False),
                loc.get('addressLineOne'), loc.get('addressLineTwo'),
                loc.get('city'), loc.get('state'), loc.get('zipCode'), loc.get('country'),
                loc.get('phoneNumber'), loc.get('email'),
                loc.get('photoUrl'), loc.get('reviewLink'),
                loc.get('latitude'), loc.get('longitude'), loc.get('timezone'),
                loc.get('spakinectLocationId'), loc.get('dosespotClinicId'),
                loc.get('dosespotClinicKey'), loc.get('externalId'),
                loc.get('description'), loc.get('isArchived', False),
                self._parse_datetime(loc.get('createdDate'))
            ))
        
        execute_values(cursor, location_query, location_values)
        print(f"✓ Synced {len(location_values)} locations")
        
        self.conn.commit()
        cursor.close()
    
    def sync_providers(self):
        """Sync providers and related data (IDEMPOTENT)"""
        print("\n" + "=" * 60)
        print("SYNCING PROVIDERS")
        print("=" * 60)
        
        providers = self.api.get_providers()
        
        if not providers:
            print("⚠ No providers found")
            return
        
        print(f"Found {len(providers)} providers")
        
        cursor = self.conn.cursor()
        
        # Sync main providers
        provider_query = """
            INSERT INTO providers (
                id, first_name, last_name, email, phone_number, user_type,
                address, address_line_two, city, state, zip_code, country, address_valid,
                location_id, primary_location_id, bio, profile_image,
                national_provider_identifier, dosespot_user_id, booking_capacity,
                show_weekends_on_calendar, show_cancelled_appointments,
                start_calendar_hour, end_calendar_hour, calendar_grid_interval,
                appointment_time_step_minutes, show_translucent_past_events, show_ghost_event,
                show_ids, show_messages_box, show_deleted_providers,
                has_google_calendar, send_gcal_invites, auto_sign_off_notes,
                external_id, firebase_uid, is_archived, last_active, created_date
            ) VALUES %s
            ON CONFLICT (id) DO UPDATE SET
                first_name = EXCLUDED.first_name,
                last_name = EXCLUDED.last_name,
                email = EXCLUDED.email,
                phone_number = EXCLUDED.phone_number,
                user_type = EXCLUDED.user_type,
                address = EXCLUDED.address,
                address_line_two = EXCLUDED.address_line_two,
                city = EXCLUDED.city,
                state = EXCLUDED.state,
                zip_code = EXCLUDED.zip_code,
                country = EXCLUDED.country,
                address_valid = EXCLUDED.address_valid,
                location_id = EXCLUDED.location_id,
                primary_location_id = EXCLUDED.primary_location_id,
                bio = EXCLUDED.bio,
                profile_image = EXCLUDED.profile_image,
                national_provider_identifier = EXCLUDED.national_provider_identifier,
                dosespot_user_id = EXCLUDED.dosespot_user_id,
                booking_capacity = EXCLUDED.booking_capacity,
                show_weekends_on_calendar = EXCLUDED.show_weekends_on_calendar,
                show_cancelled_appointments = EXCLUDED.show_cancelled_appointments,
                start_calendar_hour = EXCLUDED.start_calendar_hour,
                end_calendar_hour = EXCLUDED.end_calendar_hour,
                calendar_grid_interval = EXCLUDED.calendar_grid_interval,
                appointment_time_step_minutes = EXCLUDED.appointment_time_step_minutes,
                show_translucent_past_events = EXCLUDED.show_translucent_past_events,
                show_ghost_event = EXCLUDED.show_ghost_event,
                show_ids = EXCLUDED.show_ids,
                show_messages_box = EXCLUDED.show_messages_box,
                show_deleted_providers = EXCLUDED.show_deleted_providers,
                has_google_calendar = EXCLUDED.has_google_calendar,
                send_gcal_invites = EXCLUDED.send_gcal_invites,
                auto_sign_off_notes = EXCLUDED.auto_sign_off_notes,
                external_id = EXCLUDED.external_id,
                firebase_uid = EXCLUDED.firebase_uid,
                is_archived = EXCLUDED.is_archived,
                last_active = EXCLUDED.last_active,
                updated_date = CURRENT_TIMESTAMP
        """
        
        provider_values = []
        for prov in providers:
            provider_values.append((
                prov.get('id'), prov.get('firstName'), prov.get('lastName'),
                prov.get('email'), prov.get('phoneNumber'), prov.get('type'),
                prov.get('address'), prov.get('addressLineTwo'),
                prov.get('city'), prov.get('state'), prov.get('zipCode'),
                prov.get('country'), prov.get('addressValid'),
                prov.get('locationId'), prov.get('primaryLocationId'),
                prov.get('bio'), prov.get('profileImage'),
                prov.get('nationalProviderIdentifier'), prov.get('dosespotUserId'),
                prov.get('bookingCapacity', 1),
                prov.get('showWeekendsOnCalendar', True),
                prov.get('showCancelledAppointments', False),
                prov.get('startCalendarHour', 0), prov.get('endCalendarHour', 23),
                prov.get('calendarGridInterval'), prov.get('appointmentTimeStepMinutes'),
                prov.get('showTranslucentPastEvents', True), prov.get('showGhostEvent', False),
                prov.get('showIds', False), prov.get('showMessagesBox', True),
                prov.get('showDeletedProviders', False),
                prov.get('hasGoogleCalendar', False), prov.get('sendGcalInvites', False),
                prov.get('autoSignOffNotes', True),
                prov.get('externalId'), prov.get('firebaseUid'),
                prov.get('isArchived', False), self._parse_datetime(prov.get('lastActive')),
                self._parse_datetime(prov.get('createdDate'))
            ))
        
        execute_values(cursor, provider_query, provider_values)
        print(f"✓ Synced {len(provider_values)} providers")
        
        # Sync provider roles
        role_count = 0
        for prov in providers:
            provider_id = prov.get('id')
            roles = prov.get('roles', [])
            
            if roles:
                for role in roles:
                    cursor.execute("""
                        INSERT INTO provider_roles (id, provider_id, role_name, user_type, created_date)
                        VALUES (%s, %s, %s, %s, %s)
                        ON CONFLICT (id) DO UPDATE SET
                            role_name = EXCLUDED.role_name,
                            user_type = EXCLUDED.user_type,
                            updated_date = CURRENT_TIMESTAMP
                    """, (
                        role.get('id'),
                        provider_id,
                        role.get('name'),
                        role.get('userType'),
                        self._parse_datetime(role.get('createdDate'))
                    ))
                    role_count += 1
        
        print(f"✓ Synced {role_count} provider roles")
        
        # Sync provider visible locations
        vis_loc_count = 0
        for prov in providers:
            provider_id = prov.get('id')
            visible_locations = prov.get('visibleLocationIds', [])
            
            if visible_locations:
                # Delete existing (idempotent)
                cursor.execute("DELETE FROM provider_visible_locations WHERE provider_id = %s", (provider_id,))
                
                for loc_id in visible_locations:
                    cursor.execute("""
                        INSERT INTO provider_visible_locations (provider_id, location_id)
                        VALUES (%s, %s)
                        ON CONFLICT (provider_id, location_id) DO NOTHING
                    """, (provider_id, loc_id))
                    vis_loc_count += 1
        
        print(f"✓ Synced {vis_loc_count} provider-location relationships")
        
        self.conn.commit()
        cursor.close()
    
    def sync_services(self):
        """Sync services and related data (IDEMPOTENT)"""
        print("\n" + "=" * 60)
        print("SYNCING SERVICES")
        print("=" * 60)
        
        services = self.api.get_services()
        
        if not services:
            print("⚠ No services found")
            return
        
        print(f"Found {len(services)} services")
        
        cursor = self.conn.cursor()
        
        # Sync main services
        service_query = """
            INSERT INTO services (
                id, name, description, duration, color,
                price, display_price, cost_of_service, estimated,
                booking_fee, booking_fee_text, booking_fee_percentage,
                cancellation_cost, hours_before_cancelling_costs,
                cancellation_fee_pct_within_24h, cancellation_fee_pct_within_48h,
                refund_booking_fee_before_48h, hours_before_booking_fee_refundable,
                reminder_minutes_before, follow_up_minutes_after,
                follow_up_sms_template, confirmation_sms_template,
                cancellation_sms_template, no_show_sms_template,
                override_notice_sms_template, reminder_sms_template,
                short_notice_block, visibility, minutes_before_rebooking_allowed,
                allow_individual_provider_booking, display_order, reserved_time_minutes,
                category, brand_name, unit, sort_order,
                is_double_bookable, is_popular, only_bookable_over_the_phone,
                credit_card_required, collect_credit_card, taxable, allow_custom_pricing,
                internal_notes, auto_gfe_treatments, num_bookings, created_date
            ) VALUES %s
            ON CONFLICT (id) DO UPDATE SET
                name = EXCLUDED.name,
                description = EXCLUDED.description,
                duration = EXCLUDED.duration,
                color = EXCLUDED.color,
                price = EXCLUDED.price,
                display_price = EXCLUDED.display_price,
                cost_of_service = EXCLUDED.cost_of_service,
                estimated = EXCLUDED.estimated,
                booking_fee = EXCLUDED.booking_fee,
                booking_fee_text = EXCLUDED.booking_fee_text,
                booking_fee_percentage = EXCLUDED.booking_fee_percentage,
                cancellation_cost = EXCLUDED.cancellation_cost,
                hours_before_cancelling_costs = EXCLUDED.hours_before_cancelling_costs,
                cancellation_fee_pct_within_24h = EXCLUDED.cancellation_fee_pct_within_24h,
                cancellation_fee_pct_within_48h = EXCLUDED.cancellation_fee_pct_within_48h,
                refund_booking_fee_before_48h = EXCLUDED.refund_booking_fee_before_48h,
                hours_before_booking_fee_refundable = EXCLUDED.hours_before_booking_fee_refundable,
                reminder_minutes_before = EXCLUDED.reminder_minutes_before,
                follow_up_minutes_after = EXCLUDED.follow_up_minutes_after,
                follow_up_sms_template = EXCLUDED.follow_up_sms_template,
                confirmation_sms_template = EXCLUDED.confirmation_sms_template,
                cancellation_sms_template = EXCLUDED.cancellation_sms_template,
                no_show_sms_template = EXCLUDED.no_show_sms_template,
                override_notice_sms_template = EXCLUDED.override_notice_sms_template,
                reminder_sms_template = EXCLUDED.reminder_sms_template,
                short_notice_block = EXCLUDED.short_notice_block,
                visibility = EXCLUDED.visibility,
                minutes_before_rebooking_allowed = EXCLUDED.minutes_before_rebooking_allowed,
                allow_individual_provider_booking = EXCLUDED.allow_individual_provider_booking,
                display_order = EXCLUDED.display_order,
                reserved_time_minutes = EXCLUDED.reserved_time_minutes,
                category = EXCLUDED.category,
                brand_name = EXCLUDED.brand_name,
                unit = EXCLUDED.unit,
                sort_order = EXCLUDED.sort_order,
                is_double_bookable = EXCLUDED.is_double_bookable,
                is_popular = EXCLUDED.is_popular,
                only_bookable_over_the_phone = EXCLUDED.only_bookable_over_the_phone,
                credit_card_required = EXCLUDED.credit_card_required,
                collect_credit_card = EXCLUDED.collect_credit_card,
                taxable = EXCLUDED.taxable,
                allow_custom_pricing = EXCLUDED.allow_custom_pricing,
                internal_notes = EXCLUDED.internal_notes,
                auto_gfe_treatments = EXCLUDED.auto_gfe_treatments,
                num_bookings = EXCLUDED.num_bookings,
                updated_date = CURRENT_TIMESTAMP
        """
        
        service_values = []
        for svc in services:
            service_values.append((
                svc.get('id'), svc.get('name'), svc.get('description'), svc.get('duration'), svc.get('color'),
                svc.get('price'), svc.get('displayPrice'), svc.get('costOfService'), svc.get('estimated', False),
                svc.get('bookingFee'), svc.get('bookingFeeText'), svc.get('bookingFeePercentage'),
                svc.get('cancellationCost'), svc.get('hoursBeforeCancellingCosts'),
                svc.get('cancellationFeePctWithin24h'), svc.get('cancellationFeePctWithin48h'),
                svc.get('refundBookingFeeBefore48h', False), svc.get('hoursBeforeBookingFeeRefundable'),
                svc.get('reminderMinutesBefore'), svc.get('followUpMinutesAfter'),
                svc.get('followUpSmsTemplate'), svc.get('confirmationSmsTemplate'),
                svc.get('cancellationSmsTemplate'), svc.get('noShowSmsTemplate'),
                svc.get('overrideNoticeSmsTemplate'), svc.get('reminderSmsTemplate'),
                svc.get('shortNoticeBlock'), svc.get('visibility'), svc.get('minutesBeforeRebookingAllowed'),
                svc.get('allowIndividualProviderBooking', False), svc.get('displayOrder', 0),
                svc.get('reservedTimeMinutes'), svc.get('category'), svc.get('brandName'),
                svc.get('unit'), svc.get('sortOrder'),
                svc.get('isDoubleBookable', True), svc.get('isPopular', False),
                svc.get('onlyBookableOverThePhone', False), svc.get('creditCardRequired', False),
                svc.get('collectCreditCard', False), svc.get('taxable', False),
                svc.get('allowCustomPricing', False), svc.get('internalNotes'),
                svc.get('autoGfeTreatments'), svc.get('numBookings', 0),
                self._parse_datetime(svc.get('createdDate'))
            ))
        
        execute_values(cursor, service_query, service_values)
        print(f"✓ Synced {len(service_values)} services")
        
        # Sync service locations
        svc_loc_count = 0
        for svc in services:
            service_id = svc.get('id')
            location_ids = svc.get('locationIds', [])
            
            if location_ids:
                # Delete existing (idempotent)
                cursor.execute("DELETE FROM service_locations WHERE service_id = %s", (service_id,))
                
                for loc_id in location_ids:
                    cursor.execute("""
                        INSERT INTO service_locations (service_id, location_id)
                        VALUES (%s, %s)
                        ON CONFLICT (service_id, location_id) DO NOTHING
                    """, (service_id, loc_id))
                    svc_loc_count += 1
        
        print(f"✓ Synced {svc_loc_count} service-location relationships")
        
        # Sync service providers
        svc_prov_count = 0
        for svc in services:
            service_id = svc.get('id')
            provider_ids = svc.get('providerIds', [])
            
            if provider_ids:
                # Delete existing (idempotent)
                cursor.execute("DELETE FROM service_providers WHERE service_id = %s", (service_id,))
                
                for prov_id in provider_ids:
                    cursor.execute("""
                        INSERT INTO service_providers (service_id, provider_id)
                        VALUES (%s, %s)
                        ON CONFLICT (service_id, provider_id) DO NOTHING
                    """, (service_id, prov_id))
                    svc_prov_count += 1
        
        print(f"✓ Synced {svc_prov_count} service-provider relationships")
        
        self.conn.commit()
        cursor.close()
    
    def sync_appointments(self):
        """Sync appointments and related data (IDEMPOTENT)"""
        print("\n" + "=" * 60)
        print("SYNCING APPOINTMENTS")
        print("=" * 60)
        
        appointments = self.api.get_appointments()
        
        if not appointments:
            print("⚠ No appointments found")
            return
        
        print(f"Found {len(appointments)} appointments")
        
        cursor = self.conn.cursor()
        
        # Sync main appointments
        appt_query = """
            INSERT INTO appointments (
                id, title, start_time, end_time, event_type, status,
                location_id, location_is_virtual, recurring_event_id, capacity
            ) VALUES %s
            ON CONFLICT (id) DO UPDATE SET
                title = EXCLUDED.title,
                start_time = EXCLUDED.start_time,
                end_time = EXCLUDED.end_time,
                event_type = EXCLUDED.event_type,
                status = EXCLUDED.status,
                location_id = EXCLUDED.location_id,
                location_is_virtual = EXCLUDED.location_is_virtual,
                recurring_event_id = EXCLUDED.recurring_event_id,
                capacity = EXCLUDED.capacity,
                updated_date = CURRENT_TIMESTAMP
        """
        
        appt_values = []
        for apt in appointments:
            location = apt.get('location', {})
            appt_values.append((
                apt.get('id'), apt.get('title'),
                self._parse_datetime(apt.get('start')), self._parse_datetime(apt.get('end')),
                apt.get('type'), apt.get('status'),
                location.get('id') if location else None,
                location.get('isVirtual') if location else None,
                apt.get('recurringEventId'), apt.get('capacity')
            ))
        
        execute_values(cursor, appt_query, appt_values)
        print(f"✓ Synced {len(appt_values)} appointments")
        
        # Sync attendees
        attendee_count = 0
        for apt in appointments:
            appointment_id = apt.get('id')
            attendees = apt.get('attendees', [])
            
            if attendees:
                # Delete existing (idempotent)
                cursor.execute("DELETE FROM appointment_attendees WHERE appointment_id = %s", (appointment_id,))
                
                for attendee in attendees:
                    user = attendee.get('user', {})
                    cursor.execute("""
                        INSERT INTO appointment_attendees (
                            appointment_id, user_id, user_first_name, user_last_name,
                            user_email, user_phone_number, user_type, invite_status
                        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                        ON CONFLICT (appointment_id, user_id) DO UPDATE SET
                            user_first_name = EXCLUDED.user_first_name,
                            user_last_name = EXCLUDED.user_last_name,
                            user_email = EXCLUDED.user_email,
                            user_phone_number = EXCLUDED.user_phone_number,
                            user_type = EXCLUDED.user_type,
                            invite_status = EXCLUDED.invite_status
                    """, (
                        appointment_id, user.get('id'), user.get('firstName'), user.get('lastName'),
                        user.get('email'), user.get('phoneNumber'), user.get('type'),
                        attendee.get('inviteStatus')
                    ))
                    attendee_count += 1
        
        print(f"✓ Synced {attendee_count} appointment attendees")
        
        # Sync appointment services
        appt_svc_count = 0
        for apt in appointments:
            appointment_id = apt.get('id')
            event_services = apt.get('eventServices', [])
            
            if event_services:
                # Delete existing (idempotent)
                cursor.execute("DELETE FROM appointment_services WHERE appointment_id = %s", (appointment_id,))
                
                for es in event_services:
                    service = es.get('service', {})
                    cursor.execute("""
                        INSERT INTO appointment_services (
                            appointment_id, service_id, service_name, service_duration, service_color,
                            provider_id, start_time, end_time, external_id, is_archived
                        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    """, (
                        appointment_id, service.get('id'), service.get('name'), service.get('duration'),
                        service.get('color'), es.get('providerId'),
                        self._parse_datetime(es.get('start')), self._parse_datetime(es.get('end')),
                        es.get('externalId'), es.get('isArchived', False)
                    ))
                    appt_svc_count += 1
        
        print(f"✓ Synced {appt_svc_count} appointment services")
        
        self.conn.commit()
        cursor.close()
    
    def get_stats(self):
        """Print database statistics"""
        cursor = self.conn.cursor()
        
        print("\n" + "=" * 60)
        print("DATABASE STATISTICS")
        print("=" * 60)
        
        tables = {
            'patients': 'Patients',
            'patient_measurements': 'Patient Measurements',
            'patient_medications': 'Patient Medications',
            'appointments': 'Appointments',
            'appointment_attendees': 'Appointment Attendees',
            'appointment_services': 'Appointment Services',
            'services': 'Services',
            'service_locations': 'Service-Location Links',
            'service_providers': 'Service-Provider Links',
            'locations': 'Locations',
            'providers': 'Providers',
            'provider_roles': 'Provider Roles',
            'provider_visible_locations': 'Provider-Location Links'
        }
        
        for table, label in tables.items():
            try:
                cursor.execute(f"SELECT COUNT(*) FROM {table}")
                count = cursor.fetchone()[0]
                if count > 0:
                    print(f"  {label}: {count} records")
            except Exception as e:
                pass
        
        cursor.close()
    
    def sync_all(self):
        """Sync all data (IDEMPOTENT)"""
        print("\n" + "=" * 70)
        print("FULL DATABASE SYNC - IDEMPOTENT & REUSABLE")
        print("=" * 70)
        
        try:
            self.sync_patients()
            self.sync_locations()
            self.sync_providers()
            self.sync_services()
            self.sync_appointments()
            
            print("\n" + "=" * 70)
            print("SYNC COMPLETE")
            print("=" * 70)
            
            self.get_stats()
            
        except Exception as e:
            print(f"\n✗ Sync failed: {e}")
            self.conn.rollback()
            raise


def main():
    """Main entry point"""
    print("=" * 70)
    print("DECODA HEALTH - IDEMPOTENT DATABASE SYNC")
    print("Configuration-driven and fully reusable")
    print("=" * 70)
    
    try:
        # Load configuration
        config = Config('config.json')
        print(f"✓ Loaded configuration from config.json")
        print(f"  API: {config.api_email}")
        print(f"  Tenant: {config.api_tenant}")
        print(f"  Database: {config.db_name}@{config.db_host}:{config.db_port}")
        
        # Initialize API client
        api = DecodaAPI(config)
        api.login()
        
        # Initialize database sync
        db_sync = DatabaseSync(config, api)
        db_sync.connect()
        
        # Sync all data
        db_sync.sync_all()
        
        # Cleanup
        db_sync.disconnect()
        print("\n✓ Database connection closed")
        
        print("\n" + "=" * 70)
        print("SUCCESS: All data synced successfully!")
        print("To update auth: Edit config.json and run again.")
        print("=" * 70)
        
    except FileNotFoundError:
        print("\n✗ Error: config.json not found!")
        print("  Create config.json with your API credentials and database settings.")
        sys.exit(1)
    except Exception as e:
        print(f"\n✗ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()

