using ElbaWorld.ControlCenter.Services;
namespace ElbaWorld.ControlCenter.ViewModels;
public sealed class WorldExplorerViewModel(IControlPlaneFacade facade) : PageViewModelBase(facade, "World Explorer", "world-read-service", "GetWorld", ["resolution_proposal.create", "resolution_proposal.revise"], "elba://world", "Global presence, causal coverage, active resolution, residual boundaries, and non-executable resolution proposals.", ["Global map and registry table", "Causal coverage network", "Eight-dimension resolution matrix", "Residual-boundary ledger", "Non-executable proposal history"]);
