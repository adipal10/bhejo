"""
Courier rate engine.

Each courier is an adapter with a get_quote(order) method. Real integrations
(Porter, Borzo/Wefast, Shadowfax, Pidge, Dunzo) drop in behind this same
interface later -- swap the SIMULATED pricing math for a real API call and the
rest of the app is unchanged.

A "quote" is a dict:
    {
        "courier": "Porter",
        "supported": True/False,      # e.g. some don't do COD
        "reason": "no COD support",   # only when not supported
        "delivery_fee": 92,           # what the courier charges
        "cod_fee": 21,                # COD handling charge (0 if prepaid)
        "eta_min": 75,                # estimated minutes to deliver
        "total": 113,                 # delivery_fee + cod_fee
    }
"""

from dataclasses import dataclass


# --- Platform economics (this is how Bhejo makes money) ---------------------
# Bhejo adds a small markup on top of the courier price. Kept here so it is
# easy to tune while validating.
PLATFORM_MARKUP_PCT = 0.06   # 6% on delivery fee
PLATFORM_MARKUP_MIN = 5      # at least Rs 5 per order


@dataclass
class Order:
    """Lightweight view of an order that the rate engine needs."""
    distance_km: float
    weight_kg: float
    cod_amount: float          # 0 => prepaid

    @property
    def is_cod(self) -> bool:
        return self.cod_amount and self.cod_amount > 0


class CourierAdapter:
    name = "Base"
    base_fare = 0.0
    per_km = 0.0
    free_weight_kg = 5.0       # weight included before surcharge kicks in
    per_extra_kg = 5.0
    supports_cod = True
    cod_fee_pct = 0.015        # 1.5% of COD value
    cod_fee_min = 10.0
    base_eta_min = 60
    per_km_eta = 4             # extra minutes per km

    def _delivery_fee(self, order: Order) -> float:
        fee = self.base_fare + self.per_km * order.distance_km
        extra_weight = max(0.0, order.weight_kg - self.free_weight_kg)
        fee += extra_weight * self.per_extra_kg
        return round(fee)

    def _cod_fee(self, order: Order) -> float:
        if not order.is_cod:
            return 0.0
        return round(max(self.cod_fee_min, order.cod_amount * self.cod_fee_pct))

    def _eta(self, order: Order) -> int:
        return int(self.base_eta_min + self.per_km_eta * order.distance_km)

    def get_quote(self, order: Order) -> dict:
        if order.is_cod and not self.supports_cod:
            return {
                "courier": self.name,
                "supported": False,
                "reason": "no COD support",
                "delivery_fee": 0,
                "cod_fee": 0,
                "eta_min": 0,
                "total": 0,
            }
        delivery = self._delivery_fee(order)
        cod = self._cod_fee(order)
        return {
            "courier": self.name,
            "supported": True,
            "reason": "",
            "delivery_fee": delivery,
            "cod_fee": cod,
            "eta_min": self._eta(order),
            "total": delivery + cod,
        }


# --- SIMULATED partners -----------------------------------------------------
# Numbers are realistic same-city hyperlocal 2-wheeler economics but are NOT
# live. Replace get_quote() bodies with real API calls when accounts are ready.

class Porter(CourierAdapter):
    name = "Porter"
    base_fare = 40
    per_km = 9.0
    supports_cod = True
    base_eta_min = 55


class Borzo(CourierAdapter):
    name = "Borzo"
    base_fare = 45
    per_km = 8.5
    supports_cod = False          # prepaid-only in this sim -> shows the gap
    base_eta_min = 50


class Shadowfax(CourierAdapter):
    name = "Shadowfax"
    base_fare = 35
    per_km = 10.0
    supports_cod = True
    cod_fee_pct = 0.018
    base_eta_min = 65


class Pidge(CourierAdapter):
    name = "Pidge"
    base_fare = 42
    per_km = 8.0
    supports_cod = True
    base_eta_min = 60


class Dunzo(CourierAdapter):
    name = "Dunzo"
    base_fare = 50
    per_km = 9.5
    supports_cod = True
    cod_fee_min = 12
    base_eta_min = 45


CATALOG = [Porter(), Borzo(), Shadowfax(), Pidge(), Dunzo()]


def platform_fee(delivery_fee: float) -> float:
    return round(max(PLATFORM_MARKUP_MIN, delivery_fee * PLATFORM_MARKUP_PCT))


def get_quotes(distance_km: float, weight_kg: float, cod_amount: float) -> list[dict]:
    """Return every courier quote, cheapest supported option first.

    Each supported quote gets a `platform_fee` and `seller_pays` added so the
    seller sees the all-in number.
    """
    order = Order(distance_km=distance_km, weight_kg=weight_kg, cod_amount=cod_amount)
    quotes = [c.get_quote(order) for c in CATALOG]
    for q in quotes:
        if q["supported"]:
            q["platform_fee"] = platform_fee(q["delivery_fee"])
            q["seller_pays"] = q["total"] + q["platform_fee"]
        else:
            q["platform_fee"] = 0
            q["seller_pays"] = None
    # supported first, then by cheapest all-in price
    quotes.sort(key=lambda q: (not q["supported"], q["seller_pays"] or 1e9))
    return quotes


def cheapest(distance_km: float, weight_kg: float, cod_amount: float) -> dict | None:
    for q in get_quotes(distance_km, weight_kg, cod_amount):
        if q["supported"]:
            return q
    return None
