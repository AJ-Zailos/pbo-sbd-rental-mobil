"""
Factory Pattern:
Memusatkan instansiasi & konversi dictionary/row database menjadi objek domain
yang tervalidasi (Customer, Employee, Vehicle, Rental, Payment, VehicleReturn, Maintenance).
"""
from datetime import date, datetime
from decimal import Decimal
from typing import Any, Dict
from models.fleet import Maintenance, Vehicle
from models.person import Customer, Employee
from models.transaction import Payment, Rental, VehicleReturn


class EntityFactory:
    """Factory class untuk pembuatan objek domain tervalidasi."""

    @staticmethod
    def create_customer(data: Dict[str, Any]) -> Customer:
        return Customer(
            customer_id=data.get("customer_id"),
            full_name=data["full_name"],
            nik=data["nik"],
            phone=data["phone"],
            email=data.get("email"),
            address=data.get("address"),
            driver_license_no=data["driver_license_no"],
        )

    @staticmethod
    def create_employee(data: Dict[str, Any]) -> Employee:
        hire_date = data.get("hire_date")
        if isinstance(hire_date, str):
            hire_date = date.fromisoformat(hire_date)
        return Employee(
            employee_id=data.get("employee_id"),
            branch_id=int(data["branch_id"]),
            full_name=data["full_name"],
            position=data["position"],
            phone=data.get("phone") or "-",
            hire_date=hire_date,
        )

    @staticmethod
    def create_vehicle(data: Dict[str, Any]) -> Vehicle:
        assigned_date = data.get("assigned_date")
        if isinstance(assigned_date, str):
            assigned_date = date.fromisoformat(assigned_date)
        return Vehicle(
            vehicle_id=data.get("vehicle_id"),
            category_id=int(data["category_id"]),
            branch_id=int(data["branch_id"]),
            plate_number=data["plate_number"],
            brand=data["brand"],
            model=data["model"],
            year=int(data["year"]) if data.get("year") is not None else None,
            color=data.get("color"),
            daily_rate=Decimal(str(data["daily_rate"])),
            status=data.get("status", "available"),
            assigned_date=assigned_date,
        )

    @staticmethod
    def create_rental(data: Dict[str, Any]) -> Rental:
        start_d = data["start_date"]
        end_d = data["end_date"]
        rental_d = data.get("rental_date")
        if isinstance(start_d, str):
            start_d = date.fromisoformat(start_d)
        if isinstance(end_d, str):
            end_d = date.fromisoformat(end_d)
        if isinstance(rental_d, str):
            rental_d = date.fromisoformat(rental_d)
        return Rental(
            rental_id=data.get("rental_id"),
            customer_id=int(data["customer_id"]),
            vehicle_id=int(data["vehicle_id"]),
            employee_id=int(data["employee_id"]),
            rental_date=rental_d,
            start_date=start_d,
            end_date=end_d,
            daily_rate_applied=Decimal(str(data["daily_rate_applied"])),
            rental_status=data.get("rental_status", "booked"),
            total_price=Decimal(str(data["total_price"])) if data.get("total_price") is not None else None,
        )

    @staticmethod
    def create_payment(data: Dict[str, Any]) -> Payment:
        pay_dt = data.get("payment_date")
        if isinstance(pay_dt, str):
            pay_dt = datetime.fromisoformat(pay_dt)
        return Payment(
            payment_id=data.get("payment_id"),
            rental_id=int(data["rental_id"]),
            amount=Decimal(str(data["amount"])),
            payment_method=data["payment_method"],
            payment_status=data.get("payment_status", "pending"),
            payment_date=pay_dt,
        )

    @staticmethod
    def create_vehicle_return(data: Dict[str, Any]) -> VehicleReturn:
        ret_d = data["return_date"]
        if isinstance(ret_d, str):
            ret_d = date.fromisoformat(ret_d)
        return VehicleReturn(
            return_id=data.get("return_id"),
            rental_id=int(data["rental_id"]),
            return_date=ret_d,
            late_days=int(data.get("late_days", 0)),
            penalty_fee=Decimal(str(data.get("penalty_fee", "0"))),
            condition_note=data.get("condition_note"),
        )

    @staticmethod
    def create_maintenance(data: Dict[str, Any]) -> Maintenance:
        srv_d = data["service_date"]
        if isinstance(srv_d, str):
            srv_d = date.fromisoformat(srv_d)
        return Maintenance(
            maintenance_id=data.get("maintenance_id"),
            vehicle_id=int(data["vehicle_id"]),
            service_date=srv_d,
            description=data.get("description", ""),
            cost=Decimal(str(data.get("cost", "0"))),
            workshop_name=data.get("workshop_name"),
        )
