"""Members and tokens for the dMRV route tests. Access is granted by a membership row, never by a token claim."""
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from esg_harness import token as identity_token  # also configures the test environment

from esg_rag.database import EsgBase, get_db as get_esg_db
from esg_rag.models import ESGMembership, ESGOrganization


class Members:
    def __init__(self, app):
        engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
        EsgBase.metadata.create_all(engine)
        self.Session = sessionmaker(bind=engine)

        def override():
            with self.Session() as db:
                yield db

        app.dependency_overrides[get_esg_db] = override

    def token(self, sub, organization_id, role, **claims):
        """Add the membership and return a signed identity token for it."""
        with self.Session() as db:
            if not db.get(ESGOrganization, organization_id):
                db.add(ESGOrganization(id=organization_id, name=organization_id, created_by_sub=sub))
                db.flush()
            db.add(ESGMembership(organization_id=organization_id, user_sub=sub, role=role))
            db.commit()
        return identity_token(sub, **claims)
