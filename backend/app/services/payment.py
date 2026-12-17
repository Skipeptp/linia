from app.core.deps import require_role
from app.core.errors import fail
from app.core.security import now
from app.models import Payment, Subscription, User
from app.payments.mock_provider import MockPaymentProvider
from app.payments.provider import PaymentProvider
from app.repositories import subscription as subscriptions
from app.services.user import display_name

provider: PaymentProvider = MockPaymentProvider()


def package_view(package, tutor):
    return {"id": package.id, "tutor_id": tutor.id, "tutor_name": display_name(tutor),
            "title": package.title, "lessons": package.lessons, "price": package.price}


async def list_packages(db, user):
    packages = await subscriptions.packages(db, user)
    balances = await subscriptions.balances(db, user)
    return {"items": [package_view(package, tutor) for package, tutor in packages],
            "balances": [{"tutor_id": relation.tutor_id, "student_id": relation.student_id,
                          "name": display_name(other), "balance": balance or 0}
                         for relation, other, balance in balances]}


async def create_package(db, user, data):
    require_role(user, "tutor")
    package = Subscription(tutor_id=user.id, **data.model_dump())
    db.add(package)
    await db.commit()
    return package_view(package, user)


async def purchase(db, user, data):
    require_role(user, "student")
    await db.get(User, user.id, with_for_update=True)
    existing = await subscriptions.receipt(db, user.id, data.request_id)
    if existing is not None:
        if existing.subscription_id != data.subscription_id:
            fail(409, "Этот ключ покупки уже использован для другого пакета")
        return {"payment_id": existing.id, "balance": existing.balance_after}
    package = await db.get(Subscription, data.subscription_id)
    if package is None:
        fail(404, "Пакет не найден")
    balance = await subscriptions.for_pair(db, package.tutor_id, user.id)
    if balance is None:
        fail(404, "Пакет не найден")
    receipt = await provider.charge(amount=package.price, request_id=data.request_id)
    balance.balance += package.lessons
    payment = Payment(subscription_id=package.id, tutor_id=package.tutor_id, student_id=user.id,
                      request_id=data.request_id, provider_id=receipt, amount=package.price,
                      lessons=package.lessons, balance_after=balance.balance, created_at=now())
    db.add(payment)
    await db.commit()
    return {"payment_id": payment.id, "balance": payment.balance_after}
