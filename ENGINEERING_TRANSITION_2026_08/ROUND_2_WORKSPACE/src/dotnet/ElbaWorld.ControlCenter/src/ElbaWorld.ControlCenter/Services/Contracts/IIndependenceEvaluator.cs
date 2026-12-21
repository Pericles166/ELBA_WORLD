using ElbaWorld.ControlCenter.Models.Generated;
namespace ElbaWorld.ControlCenter.Services.Contracts; public interface IIndependenceEvaluator { IssueProjection Evaluate(TypedRef frozenPacketRef); }
