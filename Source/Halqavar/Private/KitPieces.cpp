#include "KitPieces.h"

#include "Components/InstancedStaticMeshComponent.h"

AKitPieces::AKitPieces()
{
	Instances = CreateDefaultSubobject<UInstancedStaticMeshComponent>(TEXT("Instances"));
	Instances->SetMobility(EComponentMobility::Static);
	RootComponent = Instances;
}
