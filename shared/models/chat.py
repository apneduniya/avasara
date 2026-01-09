import datetime
from sqlalchemy import Column, String, BigInteger, DateTime, Text

from models.base import BaseOrm


class ChatOrm(BaseOrm):
    __tablename__ = "chats"

    chat_id = Column(BigInteger, nullable=False)
    user_id = Column(BigInteger, nullable=False)
    username = Column(String, nullable=True)
    message_id = Column(BigInteger, nullable=False)
    message_content = Column(Text, nullable=False)
    timestamp = Column(DateTime(timezone=True), default=lambda: datetime.datetime.now(datetime.timezone.utc), nullable=False)
    chat_type = Column(String, nullable=False)
    media = Column(Text, nullable=True)
