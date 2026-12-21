using ElbaWorld.ControlCenter.Models.Generated;
namespace ElbaWorld.ControlCenter.Services.Contracts; public interface IIntegrityVerifier { Task<IssueProjection> VerifyAsync(TypedRef reference,CancellationToken cancellationToken); }
