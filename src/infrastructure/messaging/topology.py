from faststream.rabbit import ExchangeType, RabbitExchange, RabbitQueue

PAYMENTS_EXCHANGE = RabbitExchange(
    "payments", type=ExchangeType.DIRECT, durable=True
)
PAYMENTS_DLX = RabbitExchange(
    "payments.dlx", type=ExchangeType.DIRECT, durable=True
)

PAYMENTS_DLQ = RabbitQueue(
    "payments.dlq",
    durable=True,
    routing_key="dead",
)

PAYMENTS_NEW_QUEUE = RabbitQueue(
    "payments.new",
    durable=True,
    routing_key="new",
    arguments={
        "x-dead-letter-exchange": "payments.dlx",
        "x-dead-letter-routing-key": "dead",
    },
)

PAYMENTS_PROCESSED_QUEUE = RabbitQueue(
    "payments.processed",
    durable=True,
    routing_key="processed",
    arguments={
        "x-dead-letter-exchange": "payments.dlx",
        "x-dead-letter-routing-key": "dead",
    },
)

NEW_ROUTING_KEY = "new"
PROCESSED_ROUTING_KEY = "processed"
