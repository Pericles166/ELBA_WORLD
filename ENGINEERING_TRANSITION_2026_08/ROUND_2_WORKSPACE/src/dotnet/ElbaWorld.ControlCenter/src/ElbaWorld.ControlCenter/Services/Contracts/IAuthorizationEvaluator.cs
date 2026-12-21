using ElbaWorld.ControlCenter.Models.Generated;
namespace ElbaWorld.ControlCenter.Services.Contracts; public interface IAuthorizationEvaluator { PermissionProjection Evaluate(string commandType,TypedRef subjectRef); }
