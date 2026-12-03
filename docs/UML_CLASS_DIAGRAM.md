# Class Diagram (UML) — Sistem Rental Mobil (Deliverable PBO No. 6)

```mermaid
classDiagram
    class BaseEntity {
        <<abstract>>
        +validate()* void
        +to_dict()* dict
    }
    class Person {
        <<abstract>>
        -_full_name: str
        -_phone: str
        -_address: str
        +get_role_label() str
    }
    class Customer {
        +customer_id: int
        -_nik: str
        -_driver_license_no: str
        -_email: str
        +get_role_label() str
    }
    class Employee {
        +employee_id: int
        +branch_id: int
        -_position: str
        +hire_date: date
        +get_role_label() str
    }
    class Vehicle {
        +vehicle_id: int
        +category_id: int
        +branch_id: int
        +plate_number: str
        -_daily_rate: Decimal
        -_status: str
        +lock_for_booking() void
        +lock_for_rental() void
        +send_to_maintenance() void
        +release_to_available() void
        +transfer_branch(target_branch_id) void
    }
    class Rental {
        +rental_id: int
        +start_date: date
        +end_date: date
        +daily_rate_applied: Decimal
        +total_price: Decimal
        +rental_status: str
        +duration_days() int
    }
    class Payment
    class VehicleReturn
    class Maintenance
    class PricingStrategy {
        <<interface>>
        +calculate_rental_total()* Decimal
        +calculate_late_penalty()* tuple
    }
    class StandardPricingStrategy
    class WeekendSurgePricingStrategy
    class CorporateMemberPricingStrategy
    class DatabaseConnection {
        <<Singleton>>
        -_instance: DatabaseConnection
        +connect() Connection
        +transaction() Cursor
        +record_log() SqlLogEntry
    }
    class RentalAppError
    class ValidationError
    class NotFoundError
    class BusinessRuleError
    class DatabaseUnavailableError
    class RentalService
    class BasePage {
        <<abstract>>
        +service: RentalService
        +refresh() void
        +run_guarded() bool
    }
    class MainWindow {
        +switch_page(index) void
        +toggle_theme() void
        +refresh_all() void
    }

    BaseEntity <|-- Person
    BaseEntity <|-- Vehicle
    BaseEntity <|-- Rental
    BaseEntity <|-- Payment
    BaseEntity <|-- VehicleReturn
    BaseEntity <|-- Maintenance
    Person <|-- Customer
    Person <|-- Employee
    PricingStrategy <|.. StandardPricingStrategy
    PricingStrategy <|.. WeekendSurgePricingStrategy
    PricingStrategy <|.. CorporateMemberPricingStrategy
    RentalAppError <|-- ValidationError
    RentalAppError <|-- NotFoundError
    RentalAppError <|-- BusinessRuleError
    RentalAppError <|-- DatabaseUnavailableError
    BasePage <|-- FleetPage
    BasePage <|-- RentalOperationsPage
    BasePage <|-- MaintenancePage
    BasePage <|-- CustomerPage
    BasePage <|-- SqlInspectorPage
    BasePage <|-- SqlLogPage
    MainWindow o-- BasePage
    RentalService --> PricingStrategy
    RentalService --> DatabaseConnection
```
