from .demography import DemographyFederate
from .migration import MigrationFederate
from .education import EducationFederate
from .economy import EconomyFederate
from .industry import IndustryFederate
from .labor import LaborFederate
from .fiscal import FiscalFederate
from .finance import FinanceFederate
from .trade import TradeFederate
from .technology import TechnologyFederate
from .infrastructure import InfrastructureFederate
from .social import SocialFederate
from .politics import PoliticsFederate
from .political_transition import PoliticalTransitionFederate
from .culture import CultureInformationFederate
from .perception import PerceptionFederate
from .decision import ActorDecisionFederate, ActionResolutionFederate
from .diplomacy import DiplomacyFederate
from .conflict import ConflictFederate
from .agency import (
    InstitutionProposalFederate,
    InstitutionProcedureFederate,
    AuthorizedActionExecutionFederate,
)
from .multilateral import MultilateralDiplomacyFederate, MultilateralConflictFederate
from .military import MilitaryFederate
from .health import HealthFederate
from .agriculture import AgricultureFederate
from .peace import PeaceImplementationFederate
from .contingency import ContingencyFederate
from .environment import EnvironmentFederate
from .energy import EnergyResourcesFederate
from .international_order import InternationalOrderFederate
from .enterprise import EnterpriseMesoFederate
from .households import HouseholdDistributionFederate

DEFAULT_FEDERATES = [
    PeaceImplementationFederate(), EnvironmentFederate(), AgricultureFederate(), HealthFederate(),
    DemographyFederate(), MigrationFederate(), EducationFederate(),
    TechnologyFederate(), InfrastructureFederate(), EnergyResourcesFederate(), IndustryFederate(),
    EconomyFederate(), LaborFederate(), TradeFederate(), FinanceFederate(),
    FiscalFederate(), SocialFederate(), CultureInformationFederate(),
    PerceptionFederate(), ActorDecisionFederate(), InstitutionProposalFederate(),
    InstitutionProcedureFederate(), AuthorizedActionExecutionFederate(),
    PoliticsFederate(), PoliticalTransitionFederate(),
    MultilateralDiplomacyFederate(), MultilateralConflictFederate(),
    InternationalOrderFederate(), MilitaryFederate(),
    ContingencyFederate(),
]

# Source-compatibility name.  It now refers to the complete 3.2 autonomous
# decision loop, not to a worldline-specific "long peace" profile.
DEFAULT_LONG_PEACE_FEDERATES = DEFAULT_FEDERATES
