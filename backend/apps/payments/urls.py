from django.urls import path

from .views import (PaymentMethodsView, BankCompleteView, BankListView, BankQRView, CreateVNPayPaymentView,
                    VNPayIPNView, VNPayReturnView)

urlpatterns = [
    path("vnpay/create/", CreateVNPayPaymentView.as_view(), name="vnpay-create"),
    path("vnpay/return/", VNPayReturnView.as_view(), name="vnpay-return"),
    path("vnpay/ipn/", VNPayIPNView.as_view(), name="vnpay-ipn"),
    path("methods/", PaymentMethodsView.as_view(), name="payment-methods"),
    path("banks/", BankListView.as_view(), name="bank-list"),
    path("bank/qr/", BankQRView.as_view(), name="bank-qr"),
    path("bank/complete/", BankCompleteView.as_view(), name="bank-complete"),
]
