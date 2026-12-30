"""Export and deletion of everything the app keeps about a person."""

from collections.abc import Callable
from datetime import datetime, timezone

from postgrest.exceptions import APIError

from app.auth.verifier import UserClaims
from app.repositories.errors import is_missing_table
from app.repositories.fixed_income_repository import FixedIncomeRepository
from app.repositories.funds_repository import FundsRepository
from app.repositories.notifications_repository import NotificationsRepository
from app.repositories.orders_repository import OrdersRepository
from app.repositories.portfolio_repository import PortfolioRepository
from app.repositories.preferences_repository import PreferencesRepository
from app.schemas.portfolio import AccountOut
from app.services.firebase_identity import FirebaseIdentityService


class AccountService:
    def __init__(
        self,
        portfolios: PortfolioRepository,
        preferences: PreferencesRepository,
        identity: FirebaseIdentityService,
        orders: OrdersRepository,
        fixed_income: FixedIncomeRepository,
        funds: FundsRepository,
        notifications: NotificationsRepository,
    ):
        self._portfolios = portfolios
        self._preferences = preferences
        self._identity = identity
        self._orders = orders
        self._fixed_income = fixed_income
        self._funds = funds
        self._notifications = notifications

    def describe(self, claims: UserClaims) -> AccountOut:
        assets = set()
        for portfolio in self._portfolios.list_portfolios():
            if portfolio["kind"] == "real":
                assets |= {t.asset_id for t in self._portfolios.transactions(portfolio["id"])}
        return AccountOut(
            email=claims.email,
            assets_count=len(assets - {None}),
            transactions_count=self._portfolios.count_transactions(),
            orders_count=_unless_missing(self._orders.count, 0),
            fixed_income_count=_unless_missing(self._fixed_income.count, 0),
            fund_movements_count=_unless_missing(self._funds.count, 0),
        )

    def export(self, claims: UserClaims) -> dict:
        return {
            "exported_at": datetime.now(timezone.utc),
            "account": {"id": claims.sub, "email": claims.email},
            "preferences": self._preferences.get(claims.sub),
            **self._portfolios.export(),
            **_unless_missing(self._orders.export, {}),
            **_unless_missing(self._fixed_income.export, {}),
            **_unless_missing(self._funds.export, {}),
            **_unless_missing(self._notifications.export, {}),
        }

    def delete(self, claims: UserClaims) -> None:
        """Delete the person from Firestore, Firebase and Supabase.

        Supabase goes last: while the account exists the person can sign in and repeat a
        deletion that stopped halfway. Every step accepts what is already gone.
        """
        # Banco fora do ar ou sem a migration: parar antes de apagar qualquer coisa.
        self._portfolios.list_portfolios()
        self._preferences.delete(claims.sub)
        self._identity.delete_user(claims.sub)
        self._portfolios.delete_account()


def _unless_missing[T](read: Callable[[], T], default: T) -> T:
    """What ``read`` returns, or ``default`` while its migration is not applied."""
    try:
        return read()
    except APIError as error:
        if not is_missing_table(error):
            raise
        return default
