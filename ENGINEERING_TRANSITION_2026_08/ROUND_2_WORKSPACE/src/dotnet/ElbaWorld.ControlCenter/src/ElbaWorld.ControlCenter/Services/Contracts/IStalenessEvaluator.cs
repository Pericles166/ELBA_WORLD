using ElbaWorld.ControlCenter.Models.Generated;
namespace ElbaWorld.ControlCenter.Services.Contracts; public interface IStalenessEvaluator { StatusFrontierProjection Evaluate(TypedRef reference); }
