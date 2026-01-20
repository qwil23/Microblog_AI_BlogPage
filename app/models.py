from datetime import datetime, timezone
from typing import Optional
import sqlalchemy as sa
import sqlalchemy.orm as so
from app import db
from werkzeug.security import generate_password_hash, check_password_hash
from app import login
from flask_login import UserMixin
from hashlib import md5

followers = sa.Table(
    'followers',
    db.metadata,
    sa.Column('follower_id', sa.Integer, sa.ForeignKey('user.id'), primary_key=True),
    sa.Column('followed_id', sa.Integer, sa.ForeignKey('user.id'), primary_key=True)
)

#User Class
class User(UserMixin, db.Model):
    id: so.Mapped[int] = so.mapped_column(primary_key=True)
    username: so.Mapped[str] = so.mapped_column(sa.String(64), index=True, unique=True)
    email: so.Mapped[str] = so.mapped_column(sa.String(120), index=True, unique=True)
    password_hash: so.Mapped[Optional[str]] = so.mapped_column(sa.String(256))
    about_me: so.Mapped[Optional[str]] = so.mapped_column(sa.String(140))
    last_seen: so.Mapped[Optional[datetime]] = so.mapped_column(default=lambda: datetime.now(timezone.utc))
    custom_avatar_url: so.Mapped[Optional[str]] = so.mapped_column(sa.String(256))
    avatar_url: so.Mapped[Optional[str]] = so.mapped_column(sa.String(256), nullable=True)
    posts: so.WriteOnlyMapped['Post'] = so.relationship(
        back_populates='author', passive_deletes=True)
    

     #Followers / Following (many-to-many self-referential)
    followed = so.relationship(
        'User',
        secondary=followers,
        primaryjoin=(followers.c.follower_id == id),
        secondaryjoin=(followers.c.followed_id == id),
        backref=so.backref('followers', lazy='dynamic'),
        lazy='dynamic'
    )

    def follow(self, user: 'User') -> None:
        if not self.is_following(user):
            self.followed.append(user)

    def unfollow(self, user: 'User') -> None:
        if self.is_following(user):
            self.followed.remove(user)

    def is_following(self, user: 'User') -> bool:
        return self.followed.filter(
            followers.c.followed_id == user.id
        ).count() > 0

    def followers_count(self) -> int:
        return self.followers.count()

    def followed_count(self) -> int:
        return self.followed.count()
    
    def following_count(self) -> int:
        return self.followed.count()

    def followed_posts(self):
        return (
            Post.query.join(
                followers, (followers.c.followed_id == Post.user_id)
            )
            .filter(followers.c.follower_id == self.id)
            .order_by(Post.timestamp.desc())
        )

    #Created encryption for password
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    #Converts password to encryption to check if its correct
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)  

    #For profile pictures  
    def avatar(self, size):
        if self.custom_avatar_url:
            return self.custom_avatar_url
        digest = md5(self.email.lower().encode('utf-8')).hexdigest()
        return f'https://www.gravatar.com/avatar/{digest}?d=identicon&s={size}'
    
    #end of class
    def __repr__(self):
        return '<User {}>'.format(self.username)

#Post Class    
class Post(db.Model):
    id: so.Mapped[int] = so.mapped_column(primary_key=True)
    body: so.Mapped[str] = so.mapped_column(sa.String(140))
    timestamp: so.Mapped[datetime] = so.mapped_column(
        index=True, default=lambda: datetime.now(timezone.utc))
    user_id: so.Mapped[int] = so.mapped_column(sa.ForeignKey('user.id', ondelete='CASCADE'), index=True)
    author: so.Mapped[User] = so.relationship(back_populates='posts')

    #end of post class
    def __repr__(self):
        return '<Post {}>'.format(self.body)
    
@login.user_loader
def load_user(id):
    return db.session.get(User, int(id))  