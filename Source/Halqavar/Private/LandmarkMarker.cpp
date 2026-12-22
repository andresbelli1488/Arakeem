#include "LandmarkMarker.h"

#include "Components/SceneComponent.h"
#include "EngineUtils.h"

ALandmarkMarker::ALandmarkMarker()
{
	RootComponent = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
}

TArray<ALandmarkMarker*> ALandmarkMarker::GetSorted(const UWorld* World)
{
	TArray<ALandmarkMarker*> Result;
	for (TActorIterator<ALandmarkMarker> It(World); It; ++It)
	{
		Result.Add(*It);
	}
	Result.Sort([](const ALandmarkMarker& A, const ALandmarkMarker& B) { return A.Order < B.Order; });
	return Result;
}
