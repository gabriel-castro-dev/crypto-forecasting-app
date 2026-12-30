"""Export and deletion of everything the app keeps about a person."""

from datetime import datetime, timezone

from app.auth.verifier import UserClaims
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
    ):
        self._portfolios = portfolios
        self._preferences = preferences
        self._identity = identity

    def describe(self, claims: UserClaims) -> AccountOut:
        assets = set()
        for portfolio in self._portfolios.list_portfolios():
            if portfolio["kind"] == "real":
                assets |= {t.asset_id for t in self._portfolios.transactions(portfolio["id"])}
        return AccountOut(
            email=claims.email,
            assets_count=len(assets - {None}),
            transactions_count=self._portfolios.count_transactions(),
        )

    def export(self, claims: UserClaims) -> dict:
        return {
            "exported_at": datetime.now(timezone.utc),
            "account": {"id": claims.sub, "email": claims.email},
            "preferences": self._preferences.get(claims.sub),
            **self._portfolios.export(),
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
