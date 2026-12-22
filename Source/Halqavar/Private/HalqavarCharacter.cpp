#include "HalqavarCharacter.h"

#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Animation/AnimInstance.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "DayCycle.h"
#include "Engine/LocalPlayer.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "EnhancedInputComponent.h"
#include "EnhancedInputSubsystems.h"
#include "Flapwing.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/SpringArmComponent.h"
#include "HalqavarHUD.h"
#include "InputAction.h"
#include "InputMappingContext.h"
#include "InputModifiers.h"
#include "Interactable.h"
#include "Kismet/GameplayStatics.h"
#include "LandmarkMarker.h"
#include "ScorePlayer.h"
#include "VerificationDirector.h"

namespace
{
	constexpr float WalkSpeed = 420.f;
	constexpr float SprintSpeed = 1100.f;
	constexpr float FlySpeed = 2600.f;
	constexpr float FlySprintSpeed = 11000.f;
	constexpr float KillDepth = -30000.f;
	constexpr float ScanSeconds = 0.1f;

	struct FGarment { const TCHAR* Mesh; const TCHAR* Bone; };
	const FGarment Garments[] = {
		{ TEXT("Outfit_Hood"), TEXT("head") },
		{ TEXT("Outfit_Mantle"), TEXT("spine_05") },
		{ TEXT("Outfit_Belt"), TEXT("pelvis") },
		{ TEXT("Outfit_Satchel"), TEXT("pelvis") },
		{ TEXT("Outfit_Breeches_L"), TEXT("thigh_l") },
		{ TEXT("Outfit_Breeches_R"), TEXT("thigh_r") },
	};
}

AHalqavarCharacter::AHalqavarCharacter()
{
	PrimaryActorTick.bCanEverTick = true;
	GetCapsuleComponent()->InitCapsuleSize(36.f, 90.f);

	Boom = CreateDefaultSubobject<USpringArmComponent>(TEXT("Boom"));
	Boom->SetupAttachment(GetCapsuleComponent());
	Boom->bUsePawnControlRotation = true;
	Boom->ProbeSize = 14.f;

	Camera = CreateDefaultSubobject<UCameraComponent>(TEXT("Camera"));
	Camera->SetupAttachment(Boom, USpringArmComponent::SocketName);
	Camera->SetFieldOfView(85.f);

	// The body and its animation come from the engine's own mannequin; scripts/setup_mannequin.py copies them into the project.
	USkeletalMeshComponent* Body = GetMesh();
	Body->SetRelativeLocationAndRotation(FVector(0.f, 0.f, -90.f), FRotator(0.f, -90.f, 0.f));
	for (const FGarment& Garment : Garments)
	{
		UStaticMeshComponent* Piece = CreateDefaultSubobject<UStaticMeshComponent>(Garment.Mesh);
		Piece->SetupAttachment(Body);
		Piece->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Outfit.Add(Piece);
	}

	UCharacterMovementComponent* Move = GetCharacterMovement();
	Move->MaxWalkSpeed = WalkSpeed;
	Move->MaxFlySpeed = FlySpeed;
	Move->BrakingDecelerationFlying = 9000.f;
	Move->MaxAcceleration = 4096.f;
	Move->MaxStepHeight = 50.f;
	Move->SetWalkableFloorAngle(50.f);
	Move->JumpZVelocity = 520.f;
	Move->AirControl = 0.35f;
	Move->RotationRate = FRotator(0.f, 620.f, 0.f);
	ApplyView();
}

UInputAction* AHalqavarCharacter::MakeAction(const TCHAR* Name, uint8 ValueType)
{
	UInputAction* Action = NewObject<UInputAction>(this, Name);
	Action->ValueType = static_cast<EInputActionValueType>(ValueType);
	Actions.Add(Name, Action);
	return Action;
}

void AHalqavarCharacter::BuildInput()
{
	if (Mapping)
	{
		return;
	}
	Mapping = NewObject<UInputMappingContext>(this, TEXT("ExplorerMapping"));

	const uint8 Bool = static_cast<uint8>(EInputActionValueType::Boolean);
	const uint8 Axis1 = static_cast<uint8>(EInputActionValueType::Axis1D);
	const uint8 Axis2 = static_cast<uint8>(EInputActionValueType::Axis2D);

	// Maps one key onto a 2D axis action. Keys report on X; bToY moves them to Y, bNegate flips the sign.
	auto MapKey = [this](UInputAction* Action, const FKey& Key, bool bToY, bool bNegate)
	{
		FEnhancedActionKeyMapping& Entry = Mapping->MapKey(Action, Key);
		if (bToY)
		{
			Entry.Modifiers.Add(NewObject<UInputModifierSwizzleAxis>(Mapping));
		}
		if (bNegate)
		{
			Entry.Modifiers.Add(NewObject<UInputModifierNegate>(Mapping));
		}
	};

	UInputAction* Move = MakeAction(TEXT("Move"), Axis2);
	MapKey(Move, EKeys::W, true, false);
	MapKey(Move, EKeys::S, true, true);
	MapKey(Move, EKeys::D, false, false);
	MapKey(Move, EKeys::A, false, true);
	Mapping->MapKey(Move, EKeys::Gamepad_Left2D).Modifiers.Add(NewObject<UInputModifierDeadZone>(Mapping));

	UInputAction* Look = MakeAction(TEXT("Look"), Axis2);
	{
		UInputModifierNegate* FlipY = NewObject<UInputModifierNegate>(Mapping);
		FlipY->bX = false;
		FlipY->bZ = false;
		Mapping->MapKey(Look, EKeys::Mouse2D).Modifiers.Add(FlipY);
		Mapping->MapKey(Look, EKeys::Gamepad_Right2D).Modifiers.Add(NewObject<UInputModifierDeadZone>(Mapping));
	}

	UInputAction* Rise = MakeAction(TEXT("Rise"), Axis1);
	MapKey(Rise, EKeys::SpaceBar, false, false);
	MapKey(Rise, EKeys::LeftControl, false, true);
	MapKey(Rise, EKeys::Gamepad_FaceButton_Bottom, false, false);
	MapKey(Rise, EKeys::Gamepad_FaceButton_Right, false, true);

	UInputAction* Sprint = MakeAction(TEXT("Sprint"), Bool);
	Mapping->MapKey(Sprint, EKeys::LeftShift);
	Mapping->MapKey(Sprint, EKeys::Gamepad_LeftThumbstick);

	UInputAction* Time = MakeAction(TEXT("Time"), Axis1);
	MapKey(Time, EKeys::RightBracket, false, false);
	MapKey(Time, EKeys::LeftBracket, false, true);

	Mapping->MapKey(MakeAction(TEXT("Fly"), Bool), EKeys::F);
	Mapping->MapKey(Actions[TEXT("Fly")], EKeys::Gamepad_FaceButton_Top);
	Mapping->MapKey(MakeAction(TEXT("Help"), Bool), EKeys::H);
	Mapping->MapKey(MakeAction(TEXT("Use"), Bool), EKeys::E);
	Mapping->MapKey(Actions[TEXT("Use")], EKeys::Gamepad_FaceButton_Left);
	Mapping->MapKey(MakeAction(TEXT("View"), Bool), EKeys::V);
	Mapping->MapKey(Actions[TEXT("View")], EKeys::Gamepad_RightThumbstick);
	Mapping->MapKey(MakeAction(TEXT("Music"), Bool), EKeys::M);
	Mapping->MapKey(MakeAction(TEXT("Next"), Bool), EKeys::R);
	Mapping->MapKey(Actions[TEXT("Next")], EKeys::Gamepad_RightShoulder);
	Mapping->MapKey(MakeAction(TEXT("Previous"), Bool), EKeys::Q);
	Mapping->MapKey(Actions[TEXT("Previous")], EKeys::Gamepad_LeftShoulder);
}

void AHalqavarCharacter::SetupPlayerInputComponent(UInputComponent* PlayerInputComponent)
{
	Super::SetupPlayerInputComponent(PlayerInputComponent);
	BuildInput();

	UEnhancedInputComponent* Input = CastChecked<UEnhancedInputComponent>(PlayerInputComponent);
	Input->BindAction(Actions[TEXT("Move")], ETriggerEvent::Triggered, this, &AHalqavarCharacter::OnMove);
	Input->BindAction(Actions[TEXT("Look")], ETriggerEvent::Triggered, this, &AHalqavarCharacter::OnLook);
	Input->BindAction(Actions[TEXT("Rise")], ETriggerEvent::Triggered, this, &AHalqavarCharacter::OnRise);
	Input->BindAction(Actions[TEXT("Sprint")], ETriggerEvent::Triggered, this, &AHalqavarCharacter::OnSprint);
	Input->BindAction(Actions[TEXT("Sprint")], ETriggerEvent::Completed, this, &AHalqavarCharacter::OnSprint);
	Input->BindAction(Actions[TEXT("Time")], ETriggerEvent::Triggered, this, &AHalqavarCharacter::OnTime);
	Input->BindAction(Actions[TEXT("Fly")], ETriggerEvent::Started, this, &AHalqavarCharacter::OnToggleFly);
	Input->BindAction(Actions[TEXT("Help")], ETriggerEvent::Started, this, &AHalqavarCharacter::OnToggleHelp);
	Input->BindAction(Actions[TEXT("Move")], ETriggerEvent::Completed, this, &AHalqavarCharacter::OnReleaseMove);
	Input->BindAction(Actions[TEXT("Rise")], ETriggerEvent::Completed, this, &AHalqavarCharacter::OnReleaseRise);
	Input->BindAction(Actions[TEXT("Use")], ETriggerEvent::Started, this, &AHalqavarCharacter::OnUse);
	Input->BindAction(Actions[TEXT("View")], ETriggerEvent::Started, this, &AHalqavarCharacter::OnToggleView);
	Input->BindAction(Actions[TEXT("Music")], ETriggerEvent::Started, this, &AHalqavarCharacter::OnToggleMusic);
	Input->BindAction(Actions[TEXT("Next")], ETriggerEvent::Started, this, &AHalqavarCharacter::OnNextLandmark);
	Input->BindAction(Actions[TEXT("Previous")], ETriggerEvent::Started, this, &AHalqavarCharacter::OnPreviousLandmark);
}

void AHalqavarCharacter::PawnClientRestart()
{
	Super::PawnClientRestart();
	const APlayerController* PC = Cast<APlayerController>(GetController());
	if (!PC || !PC->GetLocalPlayer())
	{
		return;
	}
	if (auto* Subsystem = PC->GetLocalPlayer()->GetSubsystem<UEnhancedInputLocalPlayerSubsystem>())
	{
		BuildInput();
		Subsystem->ClearAllMappings();
		Subsystem->AddMappingContext(Mapping, 0);
	}
}

void AHalqavarCharacter::Tick(float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);

	if (Vehicle)
	{
		Vehicle->Steer(MoveAxis.Y, MoveAxis.X, RiseAxis, bSprinting);
		return;
	}
	ScanCountdown -= DeltaSeconds;
	if (ScanCountdown <= 0.f)
	{
		ScanCountdown = ScanSeconds;
		Usable = FindUsable();
	}

	const UCharacterMovementComponent* Move = GetCharacterMovement();
	if (Move->IsMovingOnGround())
	{
		LastSafeLocation = GetActorLocation();
		bHasSafeLocation = true;
	}
	else if (GetActorLocation().Z < KillDepth && bHasSafeLocation)
	{
		GetCharacterMovement()->StopMovementImmediately();
		SetActorLocation(LastSafeLocation + FVector(0.f, 0.f, 50.f), false, nullptr, ETeleportType::TeleportPhysics);
	}
}

void AHalqavarCharacter::OnMove(const FInputActionValue& Value)
{
	const FVector2D Axis = Value.Get<FVector2D>();
	MoveAxis = Axis;
	if (Vehicle)
	{
		return;
	}
	const FRotator Control = GetControlRotation();
	const FRotator Frame = bFlying ? Control : FRotator(0.f, Control.Yaw, 0.f);
	AddMovementInput(FRotationMatrix(Frame).GetUnitAxis(EAxis::X), Axis.Y);
	AddMovementInput(FRotationMatrix(Frame).GetUnitAxis(EAxis::Y), Axis.X);
}

void AHalqavarCharacter::OnLook(const FInputActionValue& Value)
{
	const FVector2D Axis = Value.Get<FVector2D>();
	AddControllerYawInput(Axis.X);
	AddControllerPitchInput(Axis.Y);
}

void AHalqavarCharacter::OnRise(const FInputActionValue& Value)
{
	const float Axis = Value.Get<float>();
	RiseAxis = Axis;
	if (Vehicle)
	{
		return;
	}
	if (bFlying)
	{
		AddMovementInput(FVector::UpVector, Axis);
	}
	else if (Axis > 0.f)
	{
		Jump();
	}
}

void AHalqavarCharacter::OnSprint(const FInputActionValue& Value)
{
	bSprinting = Value.Get<bool>();
	UCharacterMovementComponent* Move = GetCharacterMovement();
	Move->MaxWalkSpeed = bSprinting ? SprintSpeed : WalkSpeed;
	Move->MaxFlySpeed = bSprinting ? FlySprintSpeed : FlySpeed;
	Move->MaxAcceleration = bSprinting ? 16000.f : 4096.f;
}

void AHalqavarCharacter::SetFlying(bool bInFlying)
{
	bFlying = bInFlying;
	GetCharacterMovement()->SetMovementMode(bFlying ? MOVE_Flying : MOVE_Falling);
	// Solid even in flight: passing through walls would show the hollow insides of buildings.
}

void AHalqavarCharacter::OnToggleFly()
{
	if (!Vehicle)
	{
		SetFlying(!bFlying);
	}
}

void AHalqavarCharacter::OnToggleHelp()
{
	if (const APlayerController* PC = Cast<APlayerController>(GetController()))
	{
		if (AHalqavarHUD* HUD = PC->GetHUD<AHalqavarHUD>())
		{
			HUD->ToggleHelp();
		}
	}
}

void AHalqavarCharacter::OnTime(const FInputActionValue& Value)
{
	if (ADayCycle* Cycle = ADayCycle::Find(GetWorld()))
	{
		Cycle->AdvanceHours(Value.Get<float>() * GetWorld()->GetDeltaSeconds() * 2.5f);
	}
}

void AHalqavarCharacter::CycleLandmark(int32 Step)
{
	const TArray<ALandmarkMarker*> Landmarks = ALandmarkMarker::GetSorted(GetWorld());
	if (Vehicle || Landmarks.IsEmpty())
	{
		return;
	}
	const int32 Start = LandmarkIndex < 0 ? (Step > 0 ? -1 : 0) : LandmarkIndex;
	LandmarkIndex = (Start + Step + Landmarks.Num()) % Landmarks.Num();
	TravelTo(*Landmarks[LandmarkIndex]);
}

void AHalqavarCharacter::TravelTo(const ALandmarkMarker& Landmark)
{
	GetCharacterMovement()->StopMovementImmediately();
	SetActorLocation(Landmark.GetActorLocation(), false, nullptr, ETeleportType::TeleportPhysics);
	if (AController* Ctl = GetController())
	{
		Ctl->SetControlRotation(Landmark.GetActorRotation());
	}
	SetFlying(Landmark.bAerial);
}

void AHalqavarCharacter::BeginPlay()
{
	Super::BeginPlay();
	DressTraveller();
	// Architecture checks and their screenshots are taken through the traveller's eyes.
	SetThirdPerson(!AVerificationDirector::IsRequested());
}

void AHalqavarCharacter::DressTraveller()
{
	// Loaded here rather than in the constructor: class defaults would pin these assets and block the editor from rebuilding them.
	USkeletalMesh* BodyMesh = LoadObject<USkeletalMesh>(nullptr, TEXT("/Game/Characters/Mannequins/Meshes/SKM_Manny_Simple.SKM_Manny_Simple"));
	if (!BodyMesh)
	{
		UE_LOG(LogTemp, Warning, TEXT("The traveller has no body. Run scripts/setup_mannequin.py once."));
		return;
	}
	GetMesh()->SetSkeletalMeshAsset(BodyMesh);
	GetMesh()->SetAnimInstanceClass(LoadClass<UAnimInstance>(nullptr, TEXT("/Game/Characters/Mannequins/Anims/Unarmed/ABP_Unarmed.ABP_Unarmed_C")));
	UMaterialInterface* Wrap = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Play/Materials/M_TravellerWrap.M_TravellerWrap"));
	for (int32 Slot = 0; Wrap && Slot < GetMesh()->GetNumMaterials(); ++Slot)
	{
		GetMesh()->SetMaterial(Slot, Wrap);
	}
	for (int32 Index = 0; Index < Outfit.Num(); ++Index)
	{
		const FName Bone(Garments[Index].Bone);
		const FString Path = FString::Printf(TEXT("/Game/Play/Meshes/SM_%s.SM_%s"), Garments[Index].Mesh, Garments[Index].Mesh);
		Outfit[Index]->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, *Path));
		if (GetMesh()->GetBoneIndex(Bone) == INDEX_NONE)
		{
			continue;
		}
		// Garments face +X while the mannequin faces +Y. Undo the bone's rest pose so each piece sits where it was modelled.
		const FTransform Rest(BodyMesh->GetComposedRefPoseMatrix(Bone));
		const FTransform Offset = FTransform(FRotator(0.f, 90.f, 0.f)).GetRelativeTransform(Rest);
		Outfit[Index]->AttachToComponent(GetMesh(), FAttachmentTransformRules::KeepRelativeTransform, Bone);
		Outfit[Index]->SetRelativeTransform(Offset);
	}
}

void AHalqavarCharacter::ApplyView()
{
	const bool bBehind = bThirdPerson || Vehicle;
	Boom->TargetArmLength = Vehicle ? 1500.f : (bBehind ? 340.f : 0.f);
	Boom->SetRelativeLocation(FVector(0.f, 0.f, Vehicle ? 220.f : (bBehind ? 62.f : 72.f)));
	Boom->SocketOffset = bBehind && !Vehicle ? FVector(0.f, 45.f, 18.f) : FVector::ZeroVector;
	Boom->bEnableCameraLag = Vehicle != nullptr;
	Boom->CameraLagSpeed = 9.f;
	bUseControllerRotationYaw = !bBehind;
	GetCharacterMovement()->bOrientRotationToMovement = bBehind;
	GetMesh()->SetVisibility(bThirdPerson && !Vehicle, true);
}

void AHalqavarCharacter::SetThirdPerson(bool bInThirdPerson)
{
	bThirdPerson = bInThirdPerson;
	ApplyView();
}

void AHalqavarCharacter::OnToggleView()
{
	SetThirdPerson(!bThirdPerson);
}

void AHalqavarCharacter::OnToggleMusic()
{
	if (AScorePlayer* Score = AScorePlayer::Find(GetWorld()))
	{
		Score->ToggleMusic();
	}
}

AActor* AHalqavarCharacter::FindUsable() const
{
	TArray<AActor*> Candidates;
	UGameplayStatics::GetAllActorsWithInterface(this, UInteractable::StaticClass(), Candidates);
	AActor* Best = nullptr;
	float BestDistance = TNumericLimits<float>::Max();
	for (AActor* Candidate : Candidates)
	{
		const IInteractable* Item = Cast<IInteractable>(Candidate);
		const float Distance = Item ? FVector::Dist(GetActorLocation(), Item->GetUsePoint()) : TNumericLimits<float>::Max();
		if (Item && Distance < Item->GetUseRange() && Distance < BestDistance)
		{
			Best = Candidate;
			BestDistance = Distance;
		}
	}
	return Best;
}

void AHalqavarCharacter::UseNearest()
{
	if (Vehicle)
	{
		Disembark();
	}
	else if (IInteractable* Item = Cast<IInteractable>(FindUsable()))
	{
		Item->Use(*this);
	}
}

FString AHalqavarCharacter::GetUsePrompt() const
{
	if (Vehicle)
	{
		return Vehicle->IsGrounded() ? TEXT("E   Step out") : FString();
	}
	const IInteractable* Item = Cast<IInteractable>(Usable.Get());
	return Item ? TEXT("E   ") + Item->GetPrompt() : FString();
}

bool AHalqavarCharacter::IsAloftInVehicle() const
{
	return Vehicle && !Vehicle->IsGrounded();
}

void AHalqavarCharacter::Board(AFlapwing& InVehicle)
{
	SetFlying(false);
	GetCharacterMovement()->StopMovementImmediately();
	GetCharacterMovement()->DisableMovement();
	SetActorEnableCollision(false);
	Vehicle = &InVehicle;
	AttachToActor(Vehicle, FAttachmentTransformRules::KeepWorldTransform);
	SetActorTransform(FTransform(Vehicle->GetActorQuat(), Vehicle->GetSeat().GetLocation()));
	Vehicle->SetPilot(this);
	if (AController* Ctl = GetController())
	{
		Ctl->SetControlRotation(FRotator(-12.f, Vehicle->GetActorRotation().Yaw, 0.f));
	}
	ApplyView();
}

bool AHalqavarCharacter::Disembark()
{
	FVector Spot;
	const UCapsuleComponent* Capsule = GetCapsuleComponent();
	if (!Vehicle || !Vehicle->IsGrounded()
		|| !Vehicle->FindExit(Capsule->GetScaledCapsuleRadius(), Capsule->GetScaledCapsuleHalfHeight(), this, Spot))
	{
		return false;
	}
	const float Yaw = Vehicle->GetActorRotation().Yaw;
	DetachFromActor(FDetachmentTransformRules::KeepWorldTransform);
	Vehicle->SetPilot(nullptr);
	Vehicle = nullptr;
	SetActorLocationAndRotation(Spot, FRotator(0.f, Yaw, 0.f), false, nullptr, ETeleportType::TeleportPhysics);
	SetActorEnableCollision(true);
	GetCharacterMovement()->SetMovementMode(MOVE_Falling);
	ApplyView();
	return true;
}
